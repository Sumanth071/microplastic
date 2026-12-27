import math
from fastapi import APIRouter, Depends, HTTPException, Request, status
import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import ROLE_VIEWER
from app.core.deps import get_client_ip, get_current_user, get_user_permissions
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.database.session import get_db
from app.models.auth import Role, User
from app.schemas.common import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserSummary,
)
from app.services.audit_service import log_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])


def serialize_user(user: User) -> UserSummary:
    return UserSummary(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        department=user.department,
        phone=user.phone,
        is_active=user.is_active,
        role=user.role.name if user.role else ROLE_VIEWER,
        role_display_name=user.role.display_name if user.role else "Viewer",
        laboratory_id=user.laboratory_id,
        laboratory_name=user.laboratory.name if user.laboratory else None,
        permissions=sorted(list(get_user_permissions(user))),
        created_at=user.created_at,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Public self-registration defaults to read-only VIEWER role for security
    default_role = db.query(Role).filter(Role.name == ROLE_VIEWER).first()
    if not default_role:
        raise HTTPException(status_code=500, detail="Default role not configured.")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        department=payload.department,
        laboratory_id=payload.laboratory_id,
        role_id=default_role.id,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_audit(
        db,
        action="USER_REGISTERED",
        resource_type="user",
        resource_id=user.id,
        user=user,
        ip_address=get_client_ip(request),
        details={"role": default_role.name},
    )

    access = create_access_token(str(user.id), default_role.name, user.laboratory_id)
    refresh = create_refresh_token(str(user.id), default_role.name)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=serialize_user(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = (
        db.query(User)
        .filter(User.email == email, User.is_deleted == False)  # noqa: E712
        .first()
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        log_audit(
            db,
            action="LOGIN_FAILED",
            resource_type="auth",
            user_email=email,
            ip_address=get_client_ip(request),
            status="failure",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact a Super Admin.",
        )

    role_name = user.role.name if user.role else ROLE_VIEWER
    access = create_access_token(str(user.id), role_name, user.laboratory_id)
    refresh = create_refresh_token(str(user.id), role_name)

    log_audit(
        db,
        action="LOGIN_SUCCESS",
        resource_type="auth",
        resource_id=user.id,
        user=user,
        ip_address=get_client_ip(request),
    )
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=serialize_user(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token)
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )
    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")

    user = (
        db.query(User)
        .filter(User.id == int(decoded["sub"]), User.is_deleted == False)  # noqa: E712
        .first()
    )
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Account unavailable")

    role_name = user.role.name if user.role else ROLE_VIEWER
    return TokenResponse(
        access_token=create_access_token(str(user.id), role_name, user.laboratory_id),
        refresh_token=create_refresh_token(str(user.id), role_name),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=serialize_user(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    log_audit(
        db,
        action="LOGOUT",
        resource_type="auth",
        resource_id=current_user.id,
        user=current_user,
        ip_address=get_client_ip(request),
    )
    return MessageResponse(message="Logged out successfully")


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    log_audit(
        db,
        action="PASSWORD_RESET_REQUESTED",
        resource_type="auth",
        user_email=payload.email.lower().strip(),
        ip_address=get_client_ip(request),
    )
    return MessageResponse(
        message="If an account exists for that email, contact your Laboratory or Super Admin to complete a verified password reset."
    )


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)
