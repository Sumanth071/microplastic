import math
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.constants import ROLE_LAB_ADMIN, ROLE_SUPER_ADMIN
from app.core.deps import check_project_access, get_client_ip, require_permission
from app.database.session import get_db
from app.models.auth import User
from app.models.research import MicroscopicImage, ResearchProject, Sample
from app.schemas.common import MessageResponse, ProjectCreate, ProjectUpdate
from app.services.audit_service import log_audit

router = APIRouter(prefix="/projects", tags=["Research Projects"])


def _serialize_project(p: ResearchProject, db: Session):
    sample_count = db.query(func.count(Sample.id)).filter(Sample.project_id == p.id, Sample.is_deleted == False).scalar() or 0  # noqa: E712
    image_count = db.query(func.count(MicroscopicImage.id)).filter(MicroscopicImage.project_id == p.id, MicroscopicImage.is_deleted == False).scalar() or 0  # noqa: E712
    return {
        "id": p.id,
        "project_code": p.project_code,
        "title": p.title,
        "description": p.description,
        "study_area": p.study_area,
        "water_body_type": p.water_body_type,
        "status": p.status,
        "start_date": p.start_date.isoformat() if p.start_date else None,
        "end_date": p.end_date.isoformat() if p.end_date else None,
        "laboratory_id": p.laboratory_id,
        "laboratory_name": p.laboratory.name if p.laboratory else None,
        "owner_id": p.owner_id,
        "owner_name": p.owner.full_name if p.owner else None,
        "sample_count": sample_count,
        "image_count": image_count,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


@router.get("")
def list_projects(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    laboratory_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("projects:read")),
    db: Session = Depends(get_db),
):
    q = db.query(ResearchProject).filter(ResearchProject.is_deleted == False)  # noqa: E712
    if current_user.role.name != ROLE_SUPER_ADMIN and current_user.laboratory_id is not None:
        q = q.filter(ResearchProject.laboratory_id == current_user.laboratory_id)
    elif laboratory_id is not None:
        q = q.filter(ResearchProject.laboratory_id == laboratory_id)

    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(ResearchProject.title.ilike(term), ResearchProject.project_code.ilike(term), ResearchProject.study_area.ilike(term)))
    if status_filter:
        q = q.filter(ResearchProject.status == status_filter)

    total = q.count()
    items = q.order_by(ResearchProject.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [_serialize_project(p, db) for p in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    request: Request,
    current_user: User = Depends(require_permission("projects:write")),
    db: Session = Depends(get_db),
):
    code = payload.project_code or f"PRJ-{uuid.uuid4().hex[:6].upper()}"
    if db.query(ResearchProject).filter(ResearchProject.project_code == code).first():
        raise HTTPException(status_code=409, detail=f"Project code '{code}' already exists")

    lab_id = payload.laboratory_id if current_user.role.name == ROLE_SUPER_ADMIN else (payload.laboratory_id or current_user.laboratory_id)
    proj = ResearchProject(
        project_code=code,
        title=payload.title.strip(),
        description=payload.description,
        study_area=payload.study_area,
        water_body_type=payload.water_body_type,
        status=payload.status,
        start_date=payload.start_date,
        end_date=payload.end_date,
        laboratory_id=lab_id,
        owner_id=current_user.id,
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    log_audit(db, "PROJECT_CREATED", "research_project", proj.id, current_user, ip_address=get_client_ip(request), details={"code": proj.project_code})
    return _serialize_project(proj, db)


@router.get("/{project_id}")
def get_project(
    project_id: int,
    current_user: User = Depends(require_permission("projects:read")),
    db: Session = Depends(get_db),
):
    proj = db.query(ResearchProject).filter(ResearchProject.id == project_id, ResearchProject.is_deleted == False).first()  # noqa: E712
    if not proj:
        raise HTTPException(status_code=404, detail="Research project not found")
    check_project_access(current_user, proj.owner_id, proj.laboratory_id)
    return _serialize_project(proj, db)


@router.put("/{project_id}")
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    request: Request,
    current_user: User = Depends(require_permission("projects:write")),
    db: Session = Depends(get_db),
):
    proj = db.query(ResearchProject).filter(ResearchProject.id == project_id, ResearchProject.is_deleted == False).first()  # noqa: E712
    if not proj:
        raise HTTPException(status_code=404, detail="Research project not found")
    check_project_access(
        current_user,
        proj.owner_id,
        proj.laboratory_id,
        require_owner_or_admin=current_user.role.name not in (ROLE_SUPER_ADMIN, ROLE_LAB_ADMIN),
    )
    for k, v in payload.model_dump(exclude_unset=True).items():
        if k == "laboratory_id" and current_user.role.name != ROLE_SUPER_ADMIN:
            continue
        setattr(proj, k, v)
    db.commit()
    db.refresh(proj)
    log_audit(db, "PROJECT_UPDATED", "research_project", proj.id, current_user, ip_address=get_client_ip(request))
    return _serialize_project(proj, db)


@router.delete("/{project_id}", response_model=MessageResponse)
def delete_project(
    project_id: int,
    request: Request,
    current_user: User = Depends(require_permission("projects:delete")),
    db: Session = Depends(get_db),
):
    proj = db.query(ResearchProject).filter(ResearchProject.id == project_id, ResearchProject.is_deleted == False).first()  # noqa: E712
    if not proj:
        raise HTTPException(status_code=404, detail="Research project not found")
    check_project_access(
        current_user,
        proj.owner_id,
        proj.laboratory_id,
        require_owner_or_admin=current_user.role.name not in (ROLE_SUPER_ADMIN, ROLE_LAB_ADMIN),
    )
    proj.is_deleted = True
    proj.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "PROJECT_DELETED", "research_project", project_id, current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Research project deleted successfully")
