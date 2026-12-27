from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_client_ip, require_permission
from app.database.session import get_db
from app.models.analysis import AnalysisMetric, ModelConfiguration
from app.models.auth import User
from app.schemas.common import MessageResponse, ModelConfigCreate, ModelConfigUpdate
from app.services.audit_service import log_audit

router = APIRouter(tags=["Model Configurations & Evaluation"])


def _serialize_model(m: ModelConfiguration):
    exists = bool(m.weights_path and Path(m.weights_path).is_file())
    return {
        "id": m.id,
        "name": m.name,
        "task_type": m.task_type,
        "architecture": m.architecture,
        "version": m.version,
        "weights_path": m.weights_path,
        "weights_found": exists,
        "configuration_status": "WEIGHTS_FOUND" if exists else "MODEL NOT CONFIGURED",
        "input_size": m.input_size,
        "conf_threshold": m.conf_threshold,
        "iou_threshold": m.iou_threshold,
        "is_active": m.is_active,
        "description": m.description,
        "hyperparameters_json": m.hyperparameters_json,
        "created_at": m.created_at.isoformat() if m.created_at else None,
        "updated_at": m.updated_at.isoformat() if m.updated_at else None,
    }


@router.get("/models")
def list_models(
    task_type: Optional[str] = None,
    current_user: User = Depends(require_permission("models:read")),
    db: Session = Depends(get_db),
):
    q = db.query(ModelConfiguration).filter(ModelConfiguration.is_deleted == False)  # noqa: E712
    if task_type:
        q = q.filter(ModelConfiguration.task_type == task_type)
    items = q.order_by(ModelConfiguration.id.asc()).all()
    return {"items": [_serialize_model(m) for m in items], "total": len(items)}


@router.post("/models", status_code=status.HTTP_201_CREATED)
def create_model_config(
    payload: ModelConfigCreate,
    request: Request,
    current_user: User = Depends(require_permission("models:write")),
    db: Session = Depends(get_db),
):
    if db.query(ModelConfiguration).filter(ModelConfiguration.name == payload.name).first():
        raise HTTPException(status_code=409, detail="Model configuration name already exists")
    m = ModelConfiguration(**payload.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    log_audit(db, "MODEL_CONFIG_CREATED", "model_configuration", m.id, current_user, ip_address=get_client_ip(request))
    return _serialize_model(m)


@router.put("/models/{model_id}")
def update_model_config(
    model_id: int,
    payload: ModelConfigUpdate,
    request: Request,
    current_user: User = Depends(require_permission("models:write")),
    db: Session = Depends(get_db),
):
    m = db.query(ModelConfiguration).filter(ModelConfiguration.id == model_id, ModelConfiguration.is_deleted == False).first()  # noqa: E712
    if not m:
        raise HTTPException(status_code=404, detail="Model configuration not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(m, k, v)
    db.commit()
    db.refresh(m)
    log_audit(db, "MODEL_CONFIG_UPDATED", "model_configuration", m.id, current_user, ip_address=get_client_ip(request))
    return _serialize_model(m)


@router.delete("/models/{model_id}", response_model=MessageResponse)
def delete_model_config(
    model_id: int,
    request: Request,
    current_user: User = Depends(require_permission("models:write")),
    db: Session = Depends(get_db),
):
    m = db.query(ModelConfiguration).filter(ModelConfiguration.id == model_id, ModelConfiguration.is_deleted == False).first()  # noqa: E712
    if not m:
        raise HTTPException(status_code=404, detail="Model configuration not found")
    m.is_deleted = True
    m.is_active = False
    m.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "MODEL_CONFIG_DELETED", "model_configuration", model_id, current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Model configuration deleted")


@router.get("/evaluation")
def list_evaluations(
    metric_scope: Optional[str] = None,
    current_user: User = Depends(require_permission("models:read")),
    db: Session = Depends(get_db),
):
    q = db.query(AnalysisMetric)
    if metric_scope:
        q = q.filter(AnalysisMetric.metric_scope == metric_scope)
    items = q.order_by(AnalysisMetric.created_at.desc()).limit(100).all()

    models = db.query(ModelConfiguration).filter(ModelConfiguration.is_deleted == False).all()  # noqa: E712

    return {
        "items": [
            {
                "id": m.id,
                "job_id": m.job_id,
                "model_name": m.model_config.name if m.model_config else "Unassigned Model",
                "model_version": m.model_config.version if m.model_config else "—",
                "metric_scope": m.metric_scope,
                "evaluation_status": m.evaluation_status,
                "dataset_name": m.dataset_name or "Not specified",
                "precision": m.precision,
                "recall": m.recall,
                "f1_score": m.f1_score,
                "map_50": m.map_50,
                "map_50_95": m.map_50_95,
                "miou": m.miou,
                "dice_score": m.dice_score,
                "boundary_f1": m.boundary_f1,
                "per_class_metrics": m.per_class_metrics_json,
                "confusion_matrix": m.confusion_matrix_json,
                "notes": m.notes,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in items
        ],
        "models": [_serialize_model(mc) for mc in models],
        "has_evaluated_records": any(m.evaluation_status == "EVALUATED" for m in items),
        "message": (
            "Metrics below are computed strictly from ground-truth annotations and model predictions."
            if any(m.evaluation_status == "EVALUATED" for m in items)
            else "NOT EVALUATED: No ground-truth annotated validation runs have been executed yet. Upload ground-truth annotations and run evaluation with trained weights to compute genuine metrics."
        ),
    }
