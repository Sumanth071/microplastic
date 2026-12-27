"""Background analysis job runner supporting Celery + Redis and a reliable
in-process ThreadPoolExecutor fallback for single-node local execution.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Optional
import uuid

from app.core.config import settings
from app.database.session import SessionLocal
from app.ml.classical_cv import run_classical_cv_analysis
from app.ml.combined.analyzer import associate_detections_with_mask, render_combined_overlay
from app.ml.detection.yolo_detector import YOLOMicroplasticDetector
from app.ml.evaluation.evaluator import evaluate_detection
from app.ml.segmentation.segmenter import MNv4FPNSegmenter
from app.models.analysis import (
    AnalysisJob,
    AnalysisMetric,
    DetectedParticle,
    DetectionResult,
    ModelConfiguration,
    SegmentationResult,
)
from app.models.research import MicroscopicImage, Sample

_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="mp-analysis")

# Optional Celery app for multi-worker production deployments with Redis
try:
    from celery import Celery

    celery_app = Celery(
        "microplastic_worker",
        broker=settings.CELERY_BROKER_URL,
        backend=settings.CELERY_RESULT_BACKEND,
    )
except Exception:
    celery_app = None


def _append_log(job: AnalysisJob, message: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
    line = f"[{ts}] {message}"
    job.processing_logs = f"{job.processing_logs}\n{line}".strip() if job.processing_logs else line


def run_analysis_job_sync(job_id: int, engine: str = "auto") -> None:
    db = SessionLocal()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if not job:
            return
        image = db.query(MicroscopicImage).filter(MicroscopicImage.id == job.image_id).first()
        if not image:
            job.status = "failed"
            job.error_message = "Associated microscopic image not found."
            _append_log(job, "ERROR: Associated image not found.")
            db.commit()
            return

        job.status = "processing"
        job.progress_percent = 10
        job.current_step = "Initializing pipeline and loading model configuration"
        _append_log(job, f"Starting {job.analysis_type.upper()} live pipeline for image {image.image_code}")
        db.commit()

        # Resolve configured models from DB (fallback to env defaults)
        det_cfg: Optional[ModelConfiguration] = None
        if job.detection_model_id:
            det_cfg = db.query(ModelConfiguration).filter(ModelConfiguration.id == job.detection_model_id).first()
        if not det_cfg:
            det_cfg = (
                db.query(ModelConfiguration)
                .filter(ModelConfiguration.task_type == "detection", ModelConfiguration.is_active == True)  # noqa: E712
                .first()
            )

        seg_cfg: Optional[ModelConfiguration] = None
        if job.segmentation_model_id:
            seg_cfg = db.query(ModelConfiguration).filter(ModelConfiguration.id == job.segmentation_model_id).first()
        if not seg_cfg:
            seg_cfg = (
                db.query(ModelConfiguration)
                .filter(ModelConfiguration.task_type == "segmentation", ModelConfiguration.is_active == True)  # noqa: E712
                .first()
            )

        det_weights = det_cfg.weights_path if det_cfg else settings.YOLO_MODEL_PATH
        seg_weights = seg_cfg.weights_path if seg_cfg else settings.SEGMENTATION_MODEL_PATH
        conf = job.conf_threshold if job.conf_threshold is not None else settings.DEFAULT_CONF_THRESHOLD
        iou = job.iou_threshold if job.iou_threshold is not None else settings.DEFAULT_IOU_THRESHOLD

        det_output = None
        seg_output = None
        total_ms = 0.0
        uid = uuid.uuid4().hex[:8]
        annotated_out = settings.storage_path / "processed" / f"{image.image_code}_{uid}_det.png"
        mask_out = settings.storage_path / "masks" / f"{image.image_code}_{uid}_mask.png"
        overlay_out = settings.storage_path / "processed" / f"{image.image_code}_{uid}_overlay.png"

        use_classical_only = engine == "classical_cv"

        # Stage 1: Detection
        if job.analysis_type in ("detection", "combined") and not use_classical_only:
            job.progress_percent = 30
            job.current_step = "Running YOLO object detection inference"
            _append_log(job, f"Checking YOLO weights at: {det_weights}")
            db.commit()

            detector = YOLOMicroplasticDetector(
                weights_path=det_weights,
                model_name=det_cfg.name if det_cfg else "YOLO Microplastic Detector",
                model_version=det_cfg.version if det_cfg else "1.0.0",
            )
            det_output = detector.predict(
                image_path=image.file_path,
                output_annotated_path=str(annotated_out),
                conf_threshold=conf,
                iou_threshold=iou,
                imgsz=det_cfg.input_size if det_cfg else 640,
            )
            total_ms += det_output.processing_time_ms
            _append_log(job, f"YOLO status: {det_output.status} ({det_output.message or f'{det_output.total_particles} particles'})")

        # Stage 2: Segmentation
        if job.analysis_type in ("segmentation", "combined") and not use_classical_only:
            job.progress_percent = 65
            job.current_step = "Running MNv4-Conv-M-FPN semantic segmentation"
            _append_log(job, f"Checking MNv4-Conv-M-FPN weights at: {seg_weights}")
            db.commit()

            segmenter = MNv4FPNSegmenter(
                weights_path=seg_weights,
                model_name=seg_cfg.name if seg_cfg else "MNv4-Conv-M-FPN Microplastic Segmenter",
                model_version=seg_cfg.version if seg_cfg else "1.0.0",
                input_size=seg_cfg.input_size if seg_cfg else 512,
            )
            seg_output = segmenter.predict(
                image_path=image.file_path,
                output_mask_path=str(mask_out),
                output_overlay_path=str(overlay_out),
                scale_um_per_px=image.scale_um_per_px,
            )
            total_ms += seg_output.processing_time_ms
            _append_log(job, f"Segmentation status: {seg_output.status} ({seg_output.message or f'{seg_output.total_foreground_pixels} fg px'})")

        # Real OpenCV Classical CV fallback (explicitly labeled CLASSICAL_CV — never faked as YOLO/MNv4)
        needs_cv_fallback = use_classical_only or (
            engine == "auto"
            and (
                (det_output is not None and det_output.status == "model_not_configured")
                or (seg_output is not None and seg_output.status == "model_not_configured")
            )
        )
        if needs_cv_fallback:
            job.progress_percent = 70
            job.current_step = "Running Classical CV (OpenCV Morphometrics) engine"
            _append_log(
                job,
                "Invoking explicit Classical CV (OpenCV) pipeline on uploaded image "
                "(trained YOLO/MNv4-FPN weights unavailable or Classical CV selected).",
            )
            db.commit()
            cv_det, cv_seg = run_classical_cv_analysis(
                image_path=image.file_path,
                output_annotated_path=str(annotated_out) if job.analysis_type in ("detection", "combined") else None,
                output_mask_path=str(mask_out) if job.analysis_type in ("segmentation", "combined") else None,
                output_overlay_path=str(overlay_out) if job.analysis_type in ("segmentation", "combined") else None,
                conf_threshold=conf,
                iou_threshold=iou,
                scale_um_per_px=image.scale_um_per_px,
            )
            if job.analysis_type in ("detection", "combined") and (use_classical_only or det_output is None or det_output.status == "model_not_configured"):
                det_output = cv_det
            if job.analysis_type in ("segmentation", "combined") and (use_classical_only or seg_output is None or seg_output.status == "model_not_configured"):
                seg_output = cv_seg
            total_ms = cv_det.processing_time_ms
            _append_log(
                job,
                f"Classical CV completed: {cv_det.total_particles} candidate particles, {cv_seg.total_foreground_pixels} fg px in {total_ms:.1f} ms.",
            )

        # Determine overall outcome honestly (never silently switch to demo mode!)
        statuses = [o.status for o in (det_output, seg_output) if o is not None]
        if any(s == "model_not_configured" for s in statuses) and not any(s == "completed" for s in statuses):
            msgs = [o.message for o in (det_output, seg_output) if o and o.message]
            job.status = "model_not_configured"
            job.error_message = " | ".join(msgs)
            job.progress_percent = 100
            job.current_step = "MODEL NOT CONFIGURED — trained weights required for live mode"
            db.commit()
            return

        if all(s == "failed" for s in statuses):
            msgs = [o.message for o in (det_output, seg_output) if o and o.message]
            job.status = "failed"
            job.error_message = " | ".join(msgs)
            job.progress_percent = 100
            job.current_step = "Analysis failed"
            db.commit()
            return

        # Persist completed Detection Result
        if det_output and det_output.status == "completed":
            det_res = DetectionResult(
                job_id=job.id,
                image_id=image.id,
                model_name=det_output.model_name,
                model_version=det_output.model_version,
                weights_path=det_output.weights_path,
                conf_threshold=det_output.conf_threshold,
                iou_threshold=det_output.iou_threshold,
                annotated_image_path=det_output.annotated_image_path,
                total_particles=det_output.total_particles,
                class_counts_json=det_output.class_counts,
                avg_confidence=det_output.avg_confidence,
                processing_time_ms=det_output.processing_time_ms,
                is_demo=False,
                notes=det_output.message,
            )
            db.add(det_res)
            db.flush()

            enriched = associate_detections_with_mask(
                boxes=det_output.boxes,
                label_mask=seg_output.label_mask if (seg_output and seg_output.status == "completed") else None,
                scale_um_per_px=image.scale_um_per_px,
            )
            for p in enriched:
                db.add(DetectedParticle(detection_result_id=det_res.id, **p))

            # Evaluate strictly against ground-truth if present on image
            gt_boxes = (image.ground_truth_json or {}).get("boxes") if image.ground_truth_json else None
            ev = evaluate_detection(gt_boxes, enriched)
            db.add(
                AnalysisMetric(
                    job_id=job.id,
                    model_config_id=det_cfg.id if det_cfg else None,
                    metric_scope="detection",
                    evaluation_status=ev["evaluation_status"],
                    dataset_name=image.sample.name if image.sample else None,
                    precision=ev.get("precision"),
                    recall=ev.get("recall"),
                    f1_score=ev.get("f1_score"),
                    map_50=ev.get("map_50"),
                    map_50_95=ev.get("map_50_95"),
                    per_class_metrics_json=ev.get("per_class_metrics"),
                    confusion_matrix_json=ev.get("confusion_matrix"),
                    notes=ev.get("reason"),
                )
            )

        # Persist completed Segmentation Result
        if seg_output and seg_output.status == "completed":
            combined_path = None
            if det_output and det_output.status == "completed" and seg_output.label_mask is not None:
                c_out = settings.storage_path / "processed" / f"{image.image_code}_{uid}_combined.png"
                c_path, _ = render_combined_overlay(
                    image_path=image.file_path,
                    label_mask=seg_output.label_mask,
                    boxes=det_output.boxes,
                    output_path=str(c_out),
                )
                combined_path = c_path or None

            db.add(
                SegmentationResult(
                    job_id=job.id,
                    image_id=image.id,
                    model_name=seg_output.model_name,
                    architecture=seg_output.architecture,
                    model_version=seg_output.model_version,
                    weights_path=seg_output.weights_path,
                    mask_path=seg_output.mask_path,
                    overlay_path=seg_output.overlay_path,
                    combined_overlay_path=combined_path,
                    class_pixel_counts_json=seg_output.class_pixel_counts,
                    class_area_percentages_json=seg_output.class_area_percentages,
                    class_physical_area_um2_json=seg_output.class_physical_area_um2,
                    total_foreground_pixels=seg_output.total_foreground_pixels,
                    total_image_pixels=seg_output.total_image_pixels,
                    foreground_ratio=seg_output.foreground_ratio,
                    processing_time_ms=seg_output.processing_time_ms,
                    is_demo=False,
                    notes=seg_output.message,
                )
            )
            db.add(
                AnalysisMetric(
                    job_id=job.id,
                    model_config_id=seg_cfg.id if seg_cfg else None,
                    metric_scope="segmentation",
                    evaluation_status="NOT_EVALUATED",
                    dataset_name=image.sample.name if image.sample else None,
                    notes="Ground-truth segmentation mask not uploaded for this image.",
                )
            )

        # Update sample status
        sample = db.query(Sample).filter(Sample.id == image.sample_id).first()
        if sample:
            sample.status = "analyzed"

        job.status = "completed"
        job.progress_percent = 100
        job.processing_time_ms = round(total_ms, 2)
        job.current_step = "Analysis completed"
        if any(s != "completed" for s in statuses):
            partial_msgs = [o.message for o in (det_output, seg_output) if o and o.status != "completed" and o.message]
            job.error_message = "Partial completion: " + " | ".join(partial_msgs)
        _append_log(job, f"Pipeline finished in {total_ms:.1f} ms")
        db.commit()
    except Exception as exc:
        db.rollback()
        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.progress_percent = 100
            job.error_message = str(exc)
            job.current_step = "Unexpected pipeline error"
            _append_log(job, f"FATAL: {exc}")
            db.commit()
    finally:
        db.close()


if celery_app is not None:
    @celery_app.task(name="run_microplastic_analysis")
    def celery_run_analysis_job(job_id: int) -> None:
        run_analysis_job_sync(job_id)


def dispatch_analysis_job(job_id: int, run_inline: bool = False, engine: str = "auto") -> Optional[str]:
    """Dispatch job via Celery+Redis if enabled, else background ThreadPool."""
    if run_inline:
        run_analysis_job_sync(job_id, engine=engine)
        return "inline"
    if settings.USE_CELERY and celery_app is not None and engine == "auto":
        try:
            task = celery_run_analysis_job.delay(job_id)
            return task.id
        except Exception:
            pass
    _executor.submit(run_analysis_job_sync, job_id, engine)
    return "local-threadpool"
