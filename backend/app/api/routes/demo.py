import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_client_ip, require_permission
from app.database.session import get_db
from app.models.auth import User
from app.models.system import DemoDataset, DemoResult
from app.schemas.common import DemoDatasetUpdate, DemoRunRequest, MessageResponse
from app.services.audit_service import log_audit
from app.services.demo_service import execute_demo_analysis, seed_demo_datasets

router = APIRouter(prefix="/demo", tags=["Quick Demo Mode"])


def _serialize_dataset(d: DemoDataset):
    return {
        "id": d.id,
        "sample_code": d.sample_code,
        "title": d.title,
        "description": d.description,
        "category_focus": d.category_focus,
        "source_label": "DEMO DATA",
        "magnification": d.magnification,
        "scale_um_per_px": d.scale_um_per_px,
        "width_px": d.width_px,
        "height_px": d.height_px,
        "original_url": f"{settings.API_PREFIX}/demo/datasets/{d.id}/asset/original",
        "detection_url": f"{settings.API_PREFIX}/demo/datasets/{d.id}/asset/detection",
        "mask_url": f"{settings.API_PREFIX}/demo/datasets/{d.id}/asset/mask",
        "overlay_url": f"{settings.API_PREFIX}/demo/datasets/{d.id}/asset/overlay",
        "combined_url": f"{settings.API_PREFIX}/demo/datasets/{d.id}/asset/combined",
        "total_particles": len(d.precomputed_boxes_json or []),
        "precomputed_class_counts": d.precomputed_class_counts_json,
        "precomputed_pixel_counts": d.precomputed_pixel_counts_json,
        "precomputed_area_um2": d.precomputed_area_um2_json,
        "precomputed_boxes": d.precomputed_boxes_json,
        "is_active": d.is_active,
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }


def _serialize_result(r: DemoResult):
    ds = r.demo_dataset
    return {
        "id": r.id,
        "result_code": r.result_code,
        "demo_dataset_id": r.demo_dataset_id,
        "sample_code": ds.sample_code if ds else None,
        "sample_title": ds.title if ds else None,
        "category_focus": ds.category_focus if ds else None,
        "magnification": ds.magnification if ds else None,
        "scale_um_per_px": ds.scale_um_per_px if ds else None,
        "data_label": "DEMO DATA",
        "mode": "demo",
        "status": r.status,
        "total_particles": r.total_particles,
        "class_counts": r.class_counts_json,
        "pixel_counts": r.pixel_counts_json,
        "area_um2": r.area_um2_json,
        "boxes": r.boxes_json,
        "avg_confidence": r.avg_confidence,
        "processing_time_ms": r.processing_time_ms,
        "notes": r.notes,
        "executed_by_name": r.executed_by.full_name if r.executed_by else None,
        "original_url": f"{settings.API_PREFIX}/demo/datasets/{ds.id}/asset/original" if ds else None,
        "detection_url": f"{settings.API_PREFIX}/demo/datasets/{ds.id}/asset/detection" if ds else None,
        "mask_url": f"{settings.API_PREFIX}/demo/datasets/{ds.id}/asset/mask" if ds else None,
        "overlay_url": f"{settings.API_PREFIX}/demo/datasets/{ds.id}/asset/overlay" if ds else None,
        "combined_url": f"{settings.API_PREFIX}/demo/datasets/{ds.id}/asset/combined" if ds else None,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


@router.get("/datasets")
def list_demo_datasets(
    search: Optional[str] = None,
    category: Optional[str] = None,
    current_user: User = Depends(require_permission("demo:read")),
    db: Session = Depends(get_db),
):
    q = db.query(DemoDataset).filter(DemoDataset.is_deleted == False)  # noqa: E712
    if category:
        q = q.filter(DemoDataset.category_focus == category)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(DemoDataset.title.ilike(term), DemoDataset.sample_code.ilike(term)))
    items = q.order_by(DemoDataset.sample_code.asc()).all()
    return {"items": [_serialize_dataset(d) for d in items], "total": len(items), "data_label": "DEMO DATA"}


@router.get("/samples")
def list_demo_samples(
    current_user: User = Depends(require_permission("demo:read")),
    db: Session = Depends(get_db),
):
    items = (
        db.query(DemoDataset)
        .filter(DemoDataset.is_deleted == False, DemoDataset.is_active == True)  # noqa: E712
        .order_by(DemoDataset.sample_code.asc())
        .all()
    )
    return {"items": [_serialize_dataset(d) for d in items], "total": len(items), "data_label": "DEMO DATA"}


@router.put("/datasets/{dataset_id}")
def update_demo_dataset(
    dataset_id: int,
    payload: DemoDatasetUpdate,
    request: Request,
    current_user: User = Depends(require_permission("demo:manage")),
    db: Session = Depends(get_db),
):
    d = db.query(DemoDataset).filter(DemoDataset.id == dataset_id, DemoDataset.is_deleted == False).first()  # noqa: E712
    if not d:
        raise HTTPException(status_code=404, detail="Demo dataset not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(d, k, v)
    db.commit()
    db.refresh(d)
    log_audit(db, "DEMO_DATASET_UPDATED", "demo_dataset", d.id, current_user, ip_address=get_client_ip(request))
    return _serialize_dataset(d)


@router.delete("/datasets/{dataset_id}", response_model=MessageResponse)
def delete_demo_dataset(
    dataset_id: int,
    request: Request,
    current_user: User = Depends(require_permission("demo:manage")),
    db: Session = Depends(get_db),
):
    d = db.query(DemoDataset).filter(DemoDataset.id == dataset_id, DemoDataset.is_deleted == False).first()  # noqa: E712
    if not d:
        raise HTTPException(status_code=404, detail="Demo dataset not found")
    d.is_deleted = True
    d.is_active = False
    d.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "DEMO_DATASET_DELETED", "demo_dataset", dataset_id, current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Demo dataset removed")


@router.get("/datasets/{dataset_id}/asset/{kind}")
def get_demo_asset(dataset_id: int, kind: str, db: Session = Depends(get_db)):
    d = db.query(DemoDataset).filter(DemoDataset.id == dataset_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Demo sample not found")
    mapping = {
        "original": d.original_image_path,
        "detection": d.detection_image_path,
        "mask": d.mask_image_path,
        "overlay": d.overlay_image_path,
        "combined": d.combined_overlay_path,
    }
    path_str = mapping.get(kind)
    if not path_str or not Path(path_str).is_file():
        raise HTTPException(status_code=404, detail=f"Demo asset '{kind}' not found")
    return FileResponse(path_str, media_type="image/png")


@router.post("/run", status_code=status.HTTP_201_CREATED)
def run_demo(
    payload: DemoRunRequest,
    request: Request,
    current_user: User = Depends(require_permission("demo:read")),
    db: Session = Depends(get_db),
):
    d = (
        db.query(DemoDataset)
        .filter(DemoDataset.id == payload.demo_dataset_id, DemoDataset.is_deleted == False)  # noqa: E712
        .first()
    )
    if not d:
        raise HTTPException(status_code=404, detail="Demo sample not found")
    res = execute_demo_analysis(db, d, current_user, notes=payload.notes)
    log_audit(
        db,
        "DEMO_ANALYSIS_RUN",
        "demo_result",
        res.id,
        current_user,
        ip_address=get_client_ip(request),
        details={"sample_code": d.sample_code, "data_label": "DEMO DATA"},
    )
    return _serialize_result(res)


@router.get("/results")
def list_demo_results(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("demo:read")),
    db: Session = Depends(get_db),
):
    q = db.query(DemoResult).filter(DemoResult.is_deleted == False)  # noqa: E712
    total = q.count()
    items = q.order_by(DemoResult.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [_serialize_result(r) for r in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
        "data_label": "DEMO DATA",
    }


@router.delete("/results/{result_id}", response_model=MessageResponse)
def delete_demo_result(
    result_id: int,
    request: Request,
    current_user: User = Depends(require_permission("analysis:delete")),
    db: Session = Depends(get_db),
):
    r = db.query(DemoResult).filter(DemoResult.id == result_id, DemoResult.is_deleted == False).first()  # noqa: E712
    if not r:
        raise HTTPException(status_code=404, detail="Demo result not found")
    r.is_deleted = True
    r.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "DEMO_RESULT_DELETED", "demo_result", result_id, current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Demo result deleted")


@router.post("/reset", response_model=MessageResponse)
def reset_demo(
    request: Request,
    current_user: User = Depends(require_permission("demo:manage")),
    db: Session = Depends(get_db),
):
    created = seed_demo_datasets(db, force_reset=True)
    log_audit(
        db,
        "DEMO_DATASET_RESET",
        "demo_dataset",
        None,
        current_user,
        ip_address=get_client_ip(request),
        details={"recreated_count": created},
    )
    return MessageResponse(
        message=f"Demo dataset reset and reloaded ({created} synthetic samples regenerated).",
        detail={"count": created},
    )
