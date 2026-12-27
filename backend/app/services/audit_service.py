from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.models.auth import User
from app.models.system import AuditLog


def log_audit(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: Optional[Any] = None,
    user: Optional[User] = None,
    user_email: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    status: str = "success",
    commit: bool = True,
) -> AuditLog:
    entry = AuditLog(
        user_id=user.id if user else None,
        user_email=user.email if user else user_email,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        details_json=details or {},
        ip_address=ip_address,
        status=status,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry
