import math
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import ROLE_SUPER_ADMIN
from app.core.deps import check_project_access, get_client_ip, get_current_user, require_permission
from app.database.session import get_db
from app.ml.detection.yolo_detector import YOLOMicroplasticDetector
from app.ml.segmentation.segmenter import MNv4FPNSegmenter
from app.models.analysis import (
    AnalysisJob,
    DetectionResult,
    ModelConfiguration,
    SegmentationResult,
)
from app.models.auth import User
from app.models.research import MicroscopicImage
from app.schemas.common import MessageResponse, RecordUpdateRequest, RunAnalysisRequest
from app.services.audit_service import log_audit
from app.workers.job_runner import dispatch_analysis_job

router = APIRouter(prefix="/analysis", tags=["AI Analysis"])


def _serialize_job(job: AnalysisJob, include_details: bool = False):
    det = job.detection_result
    seg = job.segmentation_result
    data = {
        "id": job.id,
        "job_code": job.job_code,
        "mode": job.mode,
        "data_label": "DEMO DATA" if job.mode == "demo" else "LIVE AI ANALYSIS",
        "analysis_type": job.analysis_type,
        "status": job.status,
        "progress_percent": job.progress_percent,
        "current_step": job.current_step,
        "processing_logs": job.processing_logs,
        "error_message": job.error_message,
        "processing_time_ms": job.processing_time_ms,
        "conf_threshold": job.conf_threshold,
        "iou_threshold": job.iou_threshold,
        "image_id": job.image_id,
        "image_code": job.image.image_code if job.image else None,
        "image_filename": job.image.original_filename if job.image else None,
        "image_url": f"{settings.API_PREFIX}/images/{job.image_id}/file" if job.image_id else None,
        "scale_um_per_px": job.image.scale_um_per_px if job.image else None,
        "sample_id": job.sample_id,
        "sample_code": job.sample.sample_code if job.sample else None,
        "sample_name": job.sample.name if job.sample else None,
        "project_id": job.project_id,
        "project_title": job.project.title if job.project else None,
        "initiated_by_name": job.initiated_by.full_name if job.initiated_by else None,
        "total_particles": det.total_particles if det else 0,
        "has_detection": det is not None,
        "has_segmentation": seg is not None,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }
    if include_details:
        data["detection"] = (
            {
                "id": det.id,
                "model_name": det.model_name,
                "model_version": det.model_version,
                "weights_path": det.weights_path,
                "conf_threshold": det.conf_threshold,
                "iou_threshold": det.iou_threshold,
                "total_particles": det.total_particles,
                "class_counts": det.class_counts_json,
                "avg_confidence": det.avg_confidence,
                "processing_time_ms": det.processing_time_ms,
                "annotated_image_url": f"{settings.API_PREFIX}/analysis/{job.id}/file/detection" if det.annotated_image_path else None,
                "notes": det.notes,
                "particles": [
                    {
                        "id": p.id,
                        "particle_index": p.particle_index,
                        "class_name": p.class_name,
                        "class_id": p.class_id,
                        "confidence": p.confidence,
                        "x1": p.x1,
                        "y1": p.y1,
                        "x2": p.x2,
                        "y2": p.y2,
                        "bbox_area_px": p.bbox_area_px,
                        "mask_area_px": p.mask_area_px,
                        "physical_area_um2": p.physical_area_um2,
                        "equivalent_diameter_um": p.equivalent_diameter_um,
                        "segmentation_iou_overlap": p.segmentation_iou_overlap,
                    }
                    for p in det.particles
                ],
            }
            if det
            else None
        )
        data["segmentation"] = (
            {
                "id": seg.id,
                "model_name": seg.model_name,
                "architecture": seg.architecture,
                "model_version": seg.model_version,
                "weights_path": seg.weights_path,
                "class_pixel_counts": seg.class_pixel_counts_json,
                "class_area_percentages": seg.class_area_percentages_json,
                "class_physical_area_um2": seg.class_physical_area_um2_json,
                "total_foreground_pixels": seg.total_foreground_pixels,
                "total_image_pixels": seg.total_image_pixels,
                "foreground_ratio": seg.foreground_ratio,
                "processing_time_ms": seg.processing_time_ms,
                "mask_url": f"{settings.API_PREFIX}/analysis/{job.id}/file/mask" if seg.mask_path else None,
                "overlay_url": f"{settings.API_PREFIX}/analysis/{job.id}/file/overlay" if seg.overlay_path else None,
                "combined_overlay_url": f"{settings.API_PREFIX}/analysis/{job.id}/file/combined" if seg.combined_overlay_path else None,
                "notes": seg.notes,
            }
            if seg
            else None
        )
        data["metrics"] = [
            {
                "id": m.id,
                "metric_scope": m.metric_scope,
                "evaluation_status": m.evaluation_status,
                "precision": m.precision,
                "recall": m.recall,
                "f1_score": m.f1_score,
                "map_50": m.map_50,
                "map_50_95": m.map_50_95,
                "miou": m.miou,
                "dice_score": m.dice_score,
                "boundary_f1": m.boundary_f1,
                "notes": m.notes,
            }
            for m in job.metrics
        ]
    return data


def _enqueue(
    analysis_type: str,
    payload: RunAnalysisRequest,
    request: Request,
    current_user: User,
    db: Session,
):
    img = (
        db.query(MicroscopicImage)
        .filter(MicroscopicImage.id == payload.image_id, MicroscopicImage.is_deleted == False)  # noqa: E712
        .first()
    )
    if not img:
        raise HTTPException(status_code=404, detail="Microscopic image not found")
    check_project_access(current_user, img.uploaded_by_id, img.laboratory_id)

    job = AnalysisJob(
        job_code=f"JOB-{uuid.uuid4().hex[:8].upper()}",
        mode="live",
        analysis_type=analysis_type,
        status="pending",
        progress_percent=0,
        current_step="Queued for processing",
        conf_threshold=payload.conf_threshold,
        iou_threshold=payload.iou_threshold,
        image_id=img.id,
        sample_id=img.sample_id,
        project_id=img.project_id,
        laboratory_id=img.laboratory_id,
        initiated_by_id=current_user.id,
        detection_model_id=payload.detection_model_id,
        segmentation_model_id=payload.segmentation_model_id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    task_id = dispatch_analysis_job(job.id, run_inline=payload.run_inline, engine=payload.engine)
    job.celery_task_id = task_id
    db.commit()
    db.refresh(job)

    log_audit(
        db,
        f"ANALYSIS_{analysis_type.upper()}_STARTED",
        "analysis_job",
        job.id,
        current_user,
        ip_address=get_client_ip(request),
        details={"job_code": job.job_code, "image_code": img.image_code, "engine": payload.engine},
    )
    return _serialize_job(job, include_details=True)


@router.get("/models/status")
def check_models_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    det_cfg = (
        db.query(ModelConfiguration)
        .filter(ModelConfiguration.task_type == "detection", ModelConfiguration.is_active == True, ModelConfiguration.is_deleted == False)  # noqa: E712
        .first()
    )
    seg_cfg = (
        db.query(ModelConfiguration)
        .filter(ModelConfiguration.task_type == "segmentation", ModelConfiguration.is_active == True, ModelConfiguration.is_deleted == False)  # noqa: E712
        .first()
    )
    det_avail = YOLOMicroplasticDetector(
        weights_path=det_cfg.weights_path if det_cfg else settings.YOLO_MODEL_PATH
    ).check_availability()
    seg_avail = MNv4FPNSegmenter(
        weights_path=seg_cfg.weights_path if seg_cfg else settings.SEGMENTATION_MODEL_PATH
    ).check_availability()

    return {
        "detection": {
            **det_avail,
            "model_name": det_cfg.name if det_cfg else "YOLO Microplastic Detector",
            "version": det_cfg.version if det_cfg else "1.0.0",
        },
        "segmentation": {
            **seg_avail,
            "model_name": seg_cfg.name if seg_cfg else "MNv4-Conv-M-FPN Boundary-Aware Segmenter",
            "version": seg_cfg.version if seg_cfg else "1.0.0",
        },
        "classical_cv": {
            "available": True,
            "status": "READY",
            "name": "OpenCV Classical CV Morphometric Engine",
            "description": "Real pixel-level illumination correction, adaptive thresholding, contour segmentation, and geometric shape classification (Sphere, Fragment, Fibre, Film, Foam). Not a trained neural network.",
        },
        "live_ready": det_avail["configured"] and seg_avail["configured"],
        "analysis_available": True,
    }


@router.post("/detect", status_code=status.HTTP_202_ACCEPTED)
def run_detection(
    payload: RunAnalysisRequest,
    request: Request,
    current_user: User = Depends(require_permission("analysis:run")),
    db: Session = Depends(get_db),
):
    return _enqueue("detection", payload, request, current_user, db)


@router.post("/segment", status_code=status.HTTP_202_ACCEPTED)
def run_segmentation(
    payload: RunAnalysisRequest,
    request: Request,
    current_user: User = Depends(require_permission("analysis:run")),
    db: Session = Depends(get_db),
):
    return _enqueue("segmentation", payload, request, current_user, db)


@router.post("/combined", status_code=status.HTTP_202_ACCEPTED)
def run_combined(
    payload: RunAnalysisRequest,
    request: Request,
    current_user: User = Depends(require_permission("analysis:run")),
    db: Session = Depends(get_db),
):
    return _enqueue("combined", payload, request, current_user, db)


@router.get("/history")
def list_history(
    search: Optional[str] = None,
    analysis_type: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    project_id: Optional[int] = None,
    sample_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("analysis:read")),
    db: Session = Depends(get_db),
):
    q = db.query(AnalysisJob).filter(AnalysisJob.is_deleted == False)  # noqa: E712
    if current_user.role.name != ROLE_SUPER_ADMIN and current_user.laboratory_id is not None:
        q = q.filter(AnalysisJob.laboratory_id == current_user.laboratory_id)
    if analysis_type:
        q = q.filter(AnalysisJob.analysis_type == analysis_type)
    if status_filter:
        q = q.filter(AnalysisJob.status == status_filter)
    if project_id is not None:
        q = q.filter(AnalysisJob.project_id == project_id)
    if sample_id is not None:
        q = q.filter(AnalysisJob.sample_id == sample_id)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(AnalysisJob.job_code.ilike(term), AnalysisJob.current_step.ilike(term)))

    total = q.count()
    items = q.order_by(AnalysisJob.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [_serialize_job(j) for j in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.get("/detections")
def list_detection_records(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("analysis:read")),
    db: Session = Depends(get_db),
):
    q = db.query(DetectionResult).filter(DetectionResult.is_deleted == False)  # noqa: E712
    total = q.count()
    items = q.order_by(DetectionResult.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [
            {
                "id": d.id,
                "job_id": d.job_id,
                "image_id": d.image_id,
                "model_name": d.model_name,
                "model_version": d.model_version,
                "total_particles": d.total_particles,
                "class_counts": d.class_counts_json,
                "avg_confidence": d.avg_confidence,
                "conf_threshold": d.conf_threshold,
                "iou_threshold": d.iou_threshold,
                "processing_time_ms": d.processing_time_ms,
                "notes": d.notes,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in items
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.put("/detections/{det_id}")
def update_detection_record(
    det_id: int,
    payload: RecordUpdateRequest,
    current_user: User = Depends(require_permission("analysis:run")),
    db: Session = Depends(get_db),
):
    d = db.query(DetectionResult).filter(DetectionResult.id == det_id, DetectionResult.is_deleted == False).first()  # noqa: E712
    if not d:
        raise HTTPException(status_code=404, detail="Detection record not found")
    d.notes = payload.notes
    db.commit()
    return {"id": d.id, "notes": d.notes, "message": "Detection record updated"}


@router.get("/segmentations")
def list_segmentation_records(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("analysis:read")),
    db: Session = Depends(get_db),
):
    q = db.query(SegmentationResult).filter(SegmentationResult.is_deleted == False)  # noqa: E712
    total = q.count()
    items = q.order_by(SegmentationResult.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [
            {
                "id": s.id,
                "job_id": s.job_id,
                "image_id": s.image_id,
                "model_name": s.model_name,
                "architecture": s.architecture,
                "total_foreground_pixels": s.total_foreground_pixels,
                "foreground_ratio": s.foreground_ratio,
                "class_pixel_counts": s.class_pixel_counts_json,
                "processing_time_ms": s.processing_time_ms,
                "notes": s.notes,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in items
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.put("/segmentations/{seg_id}")
def update_segmentation_record(
    seg_id: int,
    payload: RecordUpdateRequest,
    current_user: User = Depends(require_permission("analysis:run")),
    db: Session = Depends(get_db),
):
    s = db.query(SegmentationResult).filter(SegmentationResult.id == seg_id, SegmentationResult.is_deleted == False).first()  # noqa: E712
    if not s:
        raise HTTPException(status_code=404, detail="Segmentation record not found")
    s.notes = payload.notes
    db.commit()
    return {"id": s.id, "notes": s.notes, "message": "Segmentation record updated"}


@router.get("/{job_id}")
def get_analysis_job(
    job_id: int,
    current_user: User = Depends(require_permission("analysis:read")),
    db: Session = Depends(get_db),
):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.is_deleted == False).first()  # noqa: E712
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found")
    check_project_access(current_user, job.initiated_by_id, job.laboratory_id)
    return _serialize_job(job, include_details=True)


@router.get("/{job_id}/file/{kind}")
def get_analysis_artifact(job_id: int, kind: str, db: Session = Depends(get_db)):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.is_deleted == False).first()  # noqa: E712
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found")
    path_str = None
    if kind == "detection" and job.detection_result:
        path_str = job.detection_result.annotated_image_path
    elif kind == "mask" and job.segmentation_result:
        path_str = job.segmentation_result.mask_path
    elif kind == "overlay" and job.segmentation_result:
        path_str = job.segmentation_result.overlay_path
    elif kind == "combined" and job.segmentation_result:
        path_str = job.segmentation_result.combined_overlay_path
    if not path_str or not Path(path_str).is_file():
        raise HTTPException(status_code=404, detail=f"Artifact '{kind}' unavailable")
    return FileResponse(path_str, media_type="image/png")


@router.delete("/{job_id}", response_model=MessageResponse)
def delete_analysis_job(
    job_id: int,
    request: Request,
    current_user: User = Depends(require_permission("analysis:delete")),
    db: Session = Depends(get_db),
):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.is_deleted == False).first()  # noqa: E712
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found")
    check_project_access(current_user, job.initiated_by_id, job.laboratory_id)
    job.is_deleted = True
    job.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "ANALYSIS_DELETED", "analysis_job", job_id, current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Analysis record deleted successfully")
