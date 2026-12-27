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
from app.core.deps import get_client_ip, require_permission
from app.database.session import get_db
from app.models.analysis import AnalysisJob
from app.models.auth import User
from app.models.system import DemoResult, Report
from app.reports.report_generator import generate_csv_export, generate_pdf_report
from app.schemas.common import MessageResponse, ReportGenerateRequest
from app.services.audit_service import log_audit

router = APIRouter(prefix="/reports", tags=["Scientific Reports"])


def _serialize_report(r: Report):
    return {
        "id": r.id,
        "report_code": r.report_code,
        "title": r.title,
        "report_type": r.report_type,
        "data_mode": r.data_mode,
        "data_label": "DEMO DATA" if r.data_mode == "demo" else "LIVE AI ANALYSIS",
        "file_size_bytes": r.file_size_bytes,
        "summary": r.summary_json,
        "analysis_job_id": r.analysis_job_id,
        "demo_result_id": r.demo_result_id,
        "project_id": r.project_id,
        "project_title": r.project.title if r.project else None,
        "generated_by_name": r.generated_by.full_name if r.generated_by else None,
        "download_url": f"{settings.API_PREFIX}/reports/{r.id}/download",
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_report(
    payload: ReportGenerateRequest,
    request: Request,
    current_user: User = Depends(require_permission("reports:generate")),
    db: Session = Depends(get_db),
):
    project_id = None
    lab_id = current_user.laboratory_id

    if payload.data_mode == "demo":
        if not payload.demo_result_id:
            raise HTTPException(status_code=400, detail="demo_result_id is required for demo reports")
        dr = db.query(DemoResult).filter(DemoResult.id == payload.demo_result_id, DemoResult.is_deleted == False).first()  # noqa: E712
        if not dr or not dr.demo_dataset:
            raise HTTPException(status_code=404, detail="Demo analysis result not found")
        ds = dr.demo_dataset
        particles = dr.boxes_json or []
        class_counts = dr.class_counts_json or {}
        if payload.report_type == "csv":
            file_path, size = generate_csv_export(payload.title, "demo", particles)
        else:
            file_path, size = generate_pdf_report(
                title=payload.title,
                data_mode="demo",
                metadata={
                    "sample_code": ds.sample_code,
                    "project_title": f"Quick Demo Presentation — {ds.title}",
                    "laboratory_name": "Demonstration Dataset (Precomputed)",
                    "magnification": ds.magnification,
                    "scale_um_per_px": ds.scale_um_per_px,
                    "executed_by": current_user.full_name,
                    "analysis_date": dr.created_at.strftime("%Y-%m-%d %H:%M UTC") if dr.created_at else "N/A",
                },
                images={
                    "original": ds.original_image_path,
                    "detection": ds.detection_image_path,
                    "mask": ds.mask_image_path,
                    "combined": ds.combined_overlay_path,
                },
                class_counts=class_counts,
                particles=particles,
                pixel_counts=dr.pixel_counts_json,
                area_um2=dr.area_um2_json,
                model_info={
                    "detection_model": "Precomputed Demo Detection Output (NOT Live Inference)",
                    "segmentation_model": "Precomputed Demo Segmentation Mask (NOT Live Inference)",
                },
                evaluation_metrics={"evaluation_status": "NOT_EVALUATED"},
                processing_time_ms=dr.processing_time_ms,
            )
        summary = {"total_particles": dr.total_particles, "class_counts": class_counts, "data_label": "DEMO DATA"}
    else:
        if not payload.analysis_job_id:
            raise HTTPException(status_code=400, detail="analysis_job_id is required for live reports")
        job = db.query(AnalysisJob).filter(AnalysisJob.id == payload.analysis_job_id, AnalysisJob.is_deleted == False).first()  # noqa: E712
        if not job:
            raise HTTPException(status_code=404, detail="Live analysis job not found")
        project_id = job.project_id
        lab_id = job.laboratory_id
        det = job.detection_result
        seg = job.segmentation_result
        particles = [
            {
                "particle_index": p.particle_index,
                "class_name": p.class_name,
                "confidence": p.confidence,
                "x1": p.x1,
                "y1": p.y1,
                "x2": p.x2,
                "y2": p.y2,
                "bbox_area_px": p.bbox_area_px,
                "mask_area_px": p.mask_area_px,
                "physical_area_um2": p.physical_area_um2,
                "equivalent_diameter_um": p.equivalent_diameter_um,
            }
            for p in (det.particles if det else [])
        ]
        class_counts = det.class_counts_json if det else {}
        if payload.report_type == "csv":
            file_path, size = generate_csv_export(payload.title, "live", particles)
        else:
            ev_metric = job.metrics[0] if job.metrics else None
            ev_dict = (
                {
                    "evaluation_status": ev_metric.evaluation_status,
                    "map_50": ev_metric.map_50,
                    "miou": ev_metric.miou,
                }
                if ev_metric
                else {"evaluation_status": "NOT_EVALUATED"}
            )
            file_path, size = generate_pdf_report(
                title=payload.title,
                data_mode="live",
                metadata={
                    "sample_code": job.sample.sample_code if job.sample else "N/A",
                    "project_title": job.project.title if job.project else "N/A",
                    "laboratory_name": job.project.laboratory.name if (job.project and job.project.laboratory) else "N/A",
                    "magnification": job.image.magnification if job.image else "N/A",
                    "scale_um_per_px": job.image.scale_um_per_px if job.image else None,
                    "executed_by": current_user.full_name,
                    "analysis_date": job.created_at.strftime("%Y-%m-%d %H:%M UTC") if job.created_at else "N/A",
                },
                images={
                    "original": job.image.file_path if job.image else None,
                    "detection": det.annotated_image_path if det else None,
                    "mask": seg.mask_path if seg else None,
                    "combined": seg.combined_overlay_path if seg else None,
                },
                class_counts=class_counts,
                particles=particles,
                pixel_counts=seg.class_pixel_counts_json if seg else None,
                area_um2=seg.class_physical_area_um2_json if seg else None,
                model_info={
                    "detection_model": det.model_name if det else "Not executed",
                    "segmentation_model": seg.architecture if seg else "Not executed",
                },
                evaluation_metrics=ev_dict,
                processing_time_ms=job.processing_time_ms,
            )
        summary = {"total_particles": len(particles), "class_counts": class_counts, "data_label": "LIVE AI ANALYSIS"}

    rep = Report(
        report_code=f"RPT-{uuid.uuid4().hex[:8].upper()}",
        title=payload.title,
        report_type=payload.report_type,
        data_mode=payload.data_mode,
        file_path=file_path,
        file_size_bytes=size,
        summary_json=summary,
        analysis_job_id=payload.analysis_job_id if payload.data_mode == "live" else None,
        demo_result_id=payload.demo_result_id if payload.data_mode == "demo" else None,
        project_id=project_id,
        laboratory_id=lab_id,
        generated_by_id=current_user.id,
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)

    log_audit(
        db,
        "REPORT_GENERATED",
        "report",
        rep.id,
        current_user,
        ip_address=get_client_ip(request),
        details={"type": rep.report_type, "mode": rep.data_mode},
    )
    return _serialize_report(rep)


@router.get("")
def list_reports(
    search: Optional[str] = None,
    data_mode: Optional[str] = None,
    report_type: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("reports:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Report).filter(Report.is_deleted == False)  # noqa: E712
    if current_user.role.name != ROLE_SUPER_ADMIN and current_user.laboratory_id is not None:
        q = q.filter(or_(Report.laboratory_id == current_user.laboratory_id, Report.data_mode == "demo"))
    if data_mode:
        q = q.filter(Report.data_mode == data_mode)
    if report_type:
        q = q.filter(Report.report_type == report_type)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(Report.title.ilike(term), Report.report_code.ilike(term)))

    total = q.count()
    items = q.order_by(Report.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [_serialize_report(r) for r in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    db: Session = Depends(get_db),
):
    r = db.query(Report).filter(Report.id == report_id, Report.is_deleted == False).first()  # noqa: E712
    if not r or not Path(r.file_path).is_file():
        raise HTTPException(status_code=404, detail="Report file not found")
    media = "application/pdf" if r.report_type == "pdf" else "text/csv"
    filename = f"{r.report_code}.{r.report_type}"
    return FileResponse(r.file_path, media_type=media, filename=filename)


@router.delete("/{report_id}", response_model=MessageResponse)
def delete_report(
    report_id: int,
    request: Request,
    current_user: User = Depends(require_permission("reports:delete")),
    db: Session = Depends(get_db),
):
    r = db.query(Report).filter(Report.id == report_id, Report.is_deleted == False).first()  # noqa: E712
    if not r:
        raise HTTPException(status_code=404, detail="Report not found")
    r.is_deleted = True
    r.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "REPORT_DELETED", "report", report_id, current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Report deleted successfully")
