import math
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.routes.auth import serialize_user
from app.core.constants import ROLE_LAB_ADMIN, ROLE_SUPER_ADMIN
from app.core.deps import get_client_ip, get_current_user, require_permission
from app.core.security import hash_password
from app.database.session import get_db
from app.models.auth import Laboratory, Role, User
from app.schemas.common import (
    LaboratoryCreate,
    LaboratoryUpdate,
    MessageResponse,
    UserCreate,
    UserUpdate,
)
from app.services.audit_service import log_audit

router = APIRouter(tags=["Users & Laboratories"])


# ---------- ROLES ----------
@router.get("/roles")
def list_roles(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roles = db.query(Role).order_by(Role.id.asc()).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "display_name": r.display_name,
            "description": r.description,
            "permissions": [p.code for p in r.permissions],
        }
        for r in roles
    ]


# ---------- USERS ----------
@router.get("/users")
def list_users(
    search: Optional[str] = None,
    role: Optional[str] = None,
    laboratory_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("users:read")),
    db: Session = Depends(get_db),
):
    q = db.query(User).filter(User.is_deleted == False)  # noqa: E712

    # Lab Admin only sees users in their own laboratory
    if current_user.role.name == ROLE_LAB_ADMIN and current_user.laboratory_id is not None:
        q = q.filter(User.laboratory_id == current_user.laboratory_id)
    elif laboratory_id is not None:
        q = q.filter(User.laboratory_id == laboratory_id)

    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(User.full_name.ilike(term), User.email.ilike(term), User.department.ilike(term)))
    if role:
        q = q.join(Role).filter(Role.name == role)
    if is_active is not None:
        q = q.filter(User.is_active == is_active)

    total = q.count()
    items = (
        q.order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [serialize_user(u).model_dump() for u in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    current_user: User = Depends(require_permission("users:write")),
    db: Session = Depends(get_db),
):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    # Only Super Admin can create Super Admins
    if payload.role_name == ROLE_SUPER_ADMIN and current_user.role.name != ROLE_SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admin may assign SUPER_ADMIN role")

    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail=f"Invalid role '{payload.role_name}'")

    lab_id = payload.laboratory_id
    if current_user.role.name == ROLE_LAB_ADMIN:
        lab_id = current_user.laboratory_id

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        laboratory_id=lab_id,
        department=payload.department,
        phone=payload.phone,
        is_active=payload.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_audit(
        db,
        action="USER_CREATED",
        resource_type="user",
        resource_id=user.id,
        user=current_user,
        ip_address=get_client_ip(request),
        details={"email": user.email, "role": role.name},
    )
    return serialize_user(user)


@router.get("/users/{user_id}")
def get_user(
    user_id: int,
    current_user: User = Depends(require_permission("users:read")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user.role.name == ROLE_LAB_ADMIN and current_user.laboratory_id != user.laboratory_id:
        raise HTTPException(status_code=403, detail="Cannot access user from another laboratory")
    return serialize_user(user)


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    current_user: User = Depends(require_permission("users:write")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user.role.name == ROLE_LAB_ADMIN and current_user.laboratory_id != user.laboratory_id:
        raise HTTPException(status_code=403, detail="Cannot modify user from another laboratory")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.department is not None:
        user.department = payload.department
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.is_active is not None:
        if user.id == current_user.id and not payload.is_active:
            raise HTTPException(status_code=400, detail="Cannot deactivate your own account")
        user.is_active = payload.is_active
    if payload.laboratory_id is not None and current_user.role.name == ROLE_SUPER_ADMIN:
        user.laboratory_id = payload.laboratory_id
    if payload.role_name is not None:
        if payload.role_name == ROLE_SUPER_ADMIN and current_user.role.name != ROLE_SUPER_ADMIN:
            raise HTTPException(status_code=403, detail="Only Super Admin can assign SUPER_ADMIN")
        role = db.query(Role).filter(Role.name == payload.role_name).first()
        if not role:
            raise HTTPException(status_code=400, detail=f"Invalid role '{payload.role_name}'")
        user.role_id = role.id
    if payload.password:
        user.hashed_password = hash_password(payload.password)

    db.commit()
    db.refresh(user)
    log_audit(
        db,
        action="USER_UPDATED",
        resource_type="user",
        resource_id=user.id,
        user=current_user,
        ip_address=get_client_ip(request),
    )
    return serialize_user(user)


@router.delete("/users/{user_id}", response_model=MessageResponse)
def delete_user(
    user_id: int,
    request: Request,
    current_user: User = Depends(require_permission("users:delete")),
    db: Session = Depends(get_db),
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_deleted = True
    user.is_active = False
    user.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(
        db,
        action="USER_DELETED",
        resource_type="user",
        resource_id=user_id,
        user=current_user,
        ip_address=get_client_ip(request),
    )
    return MessageResponse(message="User deleted successfully")


# ---------- LABORATORIES ----------
def _serialize_lab(lab: Laboratory):
    return {
        "id": lab.id,
        "name": lab.name,
        "code": lab.code,
        "institution": lab.institution,
        "location": lab.location,
        "contact_email": lab.contact_email,
        "description": lab.description,
        "is_active": lab.is_active,
        "created_at": lab.created_at.isoformat() if lab.created_at else None,
    }


@router.get("/laboratories")
def list_laboratories(
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    current_user: User = Depends(require_permission("labs:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Laboratory).filter(Laboratory.is_deleted == False)  # noqa: E712
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(Laboratory.name.ilike(term), Laboratory.code.ilike(term), Laboratory.institution.ilike(term)))
    total = q.count()
    items = q.order_by(Laboratory.name.asc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [_serialize_lab(l) for l in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("/laboratories", status_code=status.HTTP_201_CREATED)
def create_laboratory(
    payload: LaboratoryCreate,
    request: Request,
    current_user: User = Depends(require_permission("labs:write")),
    db: Session = Depends(get_db),
):
    if db.query(Laboratory).filter(or_(Laboratory.name == payload.name, Laboratory.code == payload.code)).first():
        raise HTTPException(status_code=409, detail="Laboratory name or code already exists")
    lab = Laboratory(**payload.model_dump())
    db.add(lab)
    db.commit()
    db.refresh(lab)
    log_audit(db, "LAB_CREATED", "laboratory", lab.id, current_user, ip_address=get_client_ip(request))
    return _serialize_lab(lab)


@router.put("/laboratories/{lab_id}")
def update_laboratory(
    lab_id: int,
    payload: LaboratoryUpdate,
    request: Request,
    current_user: User = Depends(require_permission("labs:write")),
    db: Session = Depends(get_db),
):
    lab = db.query(Laboratory).filter(Laboratory.id == lab_id, Laboratory.is_deleted == False).first()  # noqa: E712
    if not lab:
        raise HTTPException(status_code=404, detail="Laboratory not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(lab, k, v)
    db.commit()
    db.refresh(lab)
    log_audit(db, "LAB_UPDATED", "laboratory", lab.id, current_user, ip_address=get_client_ip(request))
    return _serialize_lab(lab)


@router.delete("/laboratories/{lab_id}", response_model=MessageResponse)
def delete_laboratory(
    lab_id: int,
    request: Request,
    current_user: User = Depends(require_permission("labs:write")),
    db: Session = Depends(get_db),
):
    lab = db.query(Laboratory).filter(Laboratory.id == lab_id, Laboratory.is_deleted == False).first()  # noqa: E712
    if not lab:
        raise HTTPException(status_code=404, detail="Laboratory not found")
    lab.is_deleted = True
    lab.is_active = False
    lab.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "LAB_DELETED", "laboratory", lab_id, current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Laboratory deleted")
