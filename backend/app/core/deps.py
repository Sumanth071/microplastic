from typing import Callable, Optional, Set
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from app.core.constants import ROLE_LAB_ADMIN, ROLE_SUPER_ADMIN
from app.core.security import decode_token
from app.database.session import get_db
from app.models.auth import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_permissions(user: User) -> Set[str]:
    if not user.role:
        return set()
    return {p.code for p in user.role.permissions}


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    user = (
        db.query(User)
        .filter(User.id == int(user_id), User.is_deleted == False)  # noqa: E712
        .first()
    )
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or no longer exists",
        )
    return user


def require_permission(permission_code: str) -> Callable:
    def checker(current_user: User = Depends(get_current_user)) -> User:
        perms = get_user_permissions(current_user)
        if permission_code not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: requires '{permission_code}'",
            )
        return current_user

    return checker


def require_roles(*allowed_roles: str) -> Callable:
    def checker(current_user: User = Depends(get_current_user)) -> User:
        if not current_user.role or current_user.role.name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role privileges for this action",
            )
        return current_user

    return checker


def check_project_access(
    user: User,
    project_owner_id: Optional[int],
    project_laboratory_id: Optional[int],
    require_owner_or_admin: bool = False,
) -> None:
    role_name = user.role.name if user.role else ""
    if role_name == ROLE_SUPER_ADMIN:
        return
    if role_name == ROLE_LAB_ADMIN:
        if user.laboratory_id is not None and project_laboratory_id is not None:
            if user.laboratory_id != project_laboratory_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied: resource belongs to another laboratory",
                )
        return
    # Researcher, Technician, Viewer: enforce lab scope
    if user.laboratory_id is not None and project_laboratory_id is not None:
        if user.laboratory_id != project_laboratory_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: resource belongs to another laboratory",
            )
    if require_owner_or_admin and project_owner_id is not None and project_owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you do not own this resource",
        )


def get_client_ip(request: Optional[Request]) -> Optional[str]:
    if not request:
        return None
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None
