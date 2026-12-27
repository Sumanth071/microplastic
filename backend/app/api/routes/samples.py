import math
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.constants import ROLE_SUPER_ADMIN
from app.core.deps import check_project_access, get_client_ip, require_permission
from app.database.session import get_db
from app.models.auth import User
from app.models.research import MicroscopicImage, ResearchProject, Sample
from app.schemas.common import MessageResponse, SampleCreate, SampleUpdate
from app.services.audit_service import log_audit

router = APIRouter(prefix="/samples", tags=["Laboratory Samples"])


def _serialize_sample(s: Sample, db: Session):
    img_count = db.query(func.count(MicroscopicImage.id)).filter(MicroscopicImage.sample_id == s.id, MicroscopicImage.is_deleted == False).scalar() or 0  # noqa: E712
    return {
        "id": s.id,
        "sample_code": s.sample_code,
        "name": s.name,
        "description": s.description,
        "source_type": s.source_type,
        "collection_location": s.collection_location,
        "collection_date": s.collection_date.isoformat() if s.collection_date else None,
        "depth_meters": s.depth_meters,
        "volume_liters": s.volume_liters,
        "filter_pore_size_um": s.filter_pore_size_um,
        "preservation_method": s.preservation_method,
        "status": s.status,
        "project_id": s.project_id,
        "project_title": s.project.title if s.project else None,
        "laboratory_id": s.laboratory_id,
        "laboratory_name": s.laboratory.name if s.laboratory else None,
        "created_by_id": s.created_by_id,
        "created_by_name": s.created_by.full_name if s.created_by else None,
        "image_count": img_count,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


@router.get("")
def list_samples(
    search: Optional[str] = None,
    project_id: Optional[int] = None,
    source_type: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("samples:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Sample).filter(Sample.is_deleted == False)  # noqa: E712
    if current_user.role.name != ROLE_SUPER_ADMIN and current_user.laboratory_id is not None:
        q = q.filter(Sample.laboratory_id == current_user.laboratory_id)
    if project_id is not None:
        q = q.filter(Sample.project_id == project_id)
    if source_type:
        q = q.filter(Sample.source_type == source_type)
    if status_filter:
        q = q.filter(Sample.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(Sample.name.ilike(term), Sample.sample_code.ilike(term), Sample.collection_location.ilike(term)))

    total = q.count()
    items = q.order_by(Sample.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [_serialize_sample(s, db) for s in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_sample(
    payload: SampleCreate,
    request: Request,
    current_user: User = Depends(require_permission("samples:write")),
    db: Session = Depends(get_db),
):
    proj = db.query(ResearchProject).filter(ResearchProject.id == payload.project_id, ResearchProject.is_deleted == False).first()  # noqa: E712
    if not proj:
        raise HTTPException(status_code=404, detail="Selected research project not found")
    check_project_access(current_user, proj.owner_id, proj.laboratory_id)

    code = payload.sample_code or f"SMP-{uuid.uuid4().hex[:6].upper()}"
    if db.query(Sample).filter(Sample.sample_code == code).first():
        raise HTTPException(status_code=409, detail=f"Sample code '{code}' already exists")

    sample = Sample(
        sample_code=code,
        name=payload.name.strip(),
        description=payload.description,
        source_type=payload.source_type,
        collection_location=payload.collection_location,
        collection_date=payload.collection_date,
        depth_meters=payload.depth_meters,
        volume_liters=payload.volume_liters,
        filter_pore_size_um=payload.filter_pore_size_um,
        preservation_method=payload.preservation_method,
        status=payload.status,
        project_id=proj.id,
        laboratory_id=proj.laboratory_id,
        created_by_id=current_user.id,
    )
    db.add(sample)
    db.commit()
    db.refresh(sample)
    log_audit(db, "SAMPLE_CREATED", "sample", sample.id, current_user, ip_address=get_client_ip(request), details={"sample_code": sample.sample_code})
    return _serialize_sample(sample, db)


@router.get("/{sample_id}")
def get_sample(
    sample_id: int,
    current_user: User = Depends(require_permission("samples:read")),
    db: Session = Depends(get_db),
):
    s = db.query(Sample).filter(Sample.id == sample_id, Sample.is_deleted == False).first()  # noqa: E712
    if not s:
        raise HTTPException(status_code=404, detail="Sample not found")
    check_project_access(current_user, s.created_by_id, s.laboratory_id)
    return _serialize_sample(s, db)


@router.put("/{sample_id}")
def update_sample(
    sample_id: int,
    payload: SampleUpdate,
    request: Request,
    current_user: User = Depends(require_permission("samples:write")),
    db: Session = Depends(get_db),
):
    s = db.query(Sample).filter(Sample.id == sample_id, Sample.is_deleted == False).first()  # noqa: E712
    if not s:
        raise HTTPException(status_code=404, detail="Sample not found")
    check_project_access(current_user, s.created_by_id, s.laboratory_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    db.commit()
    db.refresh(s)
    log_audit(db, "SAMPLE_UPDATED", "sample", s.id, current_user, ip_address=get_client_ip(request))
    return _serialize_sample(s, db)


@router.delete("/{sample_id}", response_model=MessageResponse)
def delete_sample(
    sample_id: int,
    request: Request,
    current_user: User = Depends(require_permission("samples:delete")),
    db: Session = Depends(get_db),
):
    s = db.query(Sample).filter(Sample.id == sample_id, Sample.is_deleted == False).first()  # noqa: E712
    if not s:
        raise HTTPException(status_code=404, detail="Sample not found")
    check_project_access(current_user, s.created_by_id, s.laboratory_id)
    s.is_deleted = True
    s.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "SAMPLE_DELETED", "sample", sample_id, current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Sample deleted successfully")
