import io
import math
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from PIL import Image
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import ALLOWED_IMAGE_EXTENSIONS, ROLE_SUPER_ADMIN
from app.core.deps import check_project_access, get_client_ip, require_permission
from app.database.session import get_db
from app.models.auth import User
from app.models.research import MicroscopicImage, Sample
from app.schemas.common import ImageMetadataUpdate, MessageResponse
from app.services.audit_service import log_audit

router = APIRouter(prefix="/images", tags=["Microscopic Images"])


def _serialize_image(img: MicroscopicImage):
    return {
        "id": img.id,
        "image_code": img.image_code,
        "original_filename": img.original_filename,
        "mime_type": img.mime_type,
        "file_size_bytes": img.file_size_bytes,
        "width_px": img.width_px,
        "height_px": img.height_px,
        "magnification": img.magnification,
        "microscope_model": img.microscope_model,
        "illumination_mode": img.illumination_mode,
        "scale_um_per_px": img.scale_um_per_px,
        "notes": img.notes,
        "has_ground_truth": bool(img.ground_truth_json),
        "sample_id": img.sample_id,
        "sample_code": img.sample.sample_code if img.sample else None,
        "sample_name": img.sample.name if img.sample else None,
        "project_id": img.project_id,
        "project_title": img.project.title if img.project else None,
        "laboratory_id": img.laboratory_id,
        "uploaded_by_id": img.uploaded_by_id,
        "uploaded_by_name": img.uploaded_by.full_name if img.uploaded_by else None,
        "file_url": f"{settings.API_PREFIX}/images/{img.id}/file",
        "created_at": img.created_at.isoformat() if img.created_at else None,
    }


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_images(
    request: Request,
    files: List[UploadFile] = File(...),
    sample_id: int = Form(...),
    magnification: Optional[str] = Form(None),
    microscope_model: Optional[str] = Form(None),
    illumination_mode: Optional[str] = Form(None),
    scale_um_per_px: Optional[float] = Form(None),
    notes: Optional[str] = Form(None),
    current_user: User = Depends(require_permission("images:upload")),
    db: Session = Depends(get_db),
):
    sample = db.query(Sample).filter(Sample.id == sample_id, Sample.is_deleted == False).first()  # noqa: E712
    if not sample:
        raise HTTPException(status_code=404, detail="Sample not found")
    check_project_access(current_user, sample.created_by_id, sample.laboratory_id)

    uploads_dir = settings.storage_path / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    created = []

    for f in files:
        ext = Path(f.filename or "").suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format '{ext}'. Allowed: JPG, JPEG, PNG, TIFF.",
            )
        content = await f.read()
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=400,
                detail=f"File '{f.filename}' exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.",
            )

        # Validate image integrity and extract dimensions
        try:
            with Image.open(io.BytesIO(content)) as pil_img:
                width_px, height_px = pil_img.size
        except Exception:
            raise HTTPException(status_code=400, detail=f"File '{f.filename}' is not a valid image.")

        img_code = f"IMG-{uuid.uuid4().hex[:8].upper()}"
        stored_name = f"{img_code}{ext}"
        dest = uploads_dir / stored_name
        dest.write_bytes(content)

        # Note: if TIFF uploaded, we still store original TIFF and serve PNG preview cleanly
        img_rec = MicroscopicImage(
            image_code=img_code,
            original_filename=f.filename or stored_name,
            stored_filename=stored_name,
            file_path=str(dest),
            mime_type=f.content_type or "image/png",
            file_size_bytes=len(content),
            width_px=width_px,
            height_px=height_px,
            magnification=magnification,
            microscope_model=microscope_model,
            illumination_mode=illumination_mode,
            scale_um_per_px=scale_um_per_px if (scale_um_per_px and scale_um_per_px > 0) else None,
            notes=notes,
            sample_id=sample.id,
            project_id=sample.project_id,
            laboratory_id=sample.laboratory_id,
            uploaded_by_id=current_user.id,
        )
        db.add(img_rec)
        db.flush()
        created.append(img_rec)

    if sample.status == "registered" and created:
        sample.status = "imaged"
    db.commit()
    for r in created:
        db.refresh(r)

    log_audit(
        db,
        "IMAGES_UPLOADED",
        "microscopic_image",
        sample.id,
        current_user,
        ip_address=get_client_ip(request),
        details={"count": len(created), "sample_code": sample.sample_code},
    )
    return {"uploaded": len(created), "items": [_serialize_image(r) for r in created]}


@router.get("")
def list_images(
    search: Optional[str] = None,
    sample_id: Optional[int] = None,
    project_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("images:read")),
    db: Session = Depends(get_db),
):
    q = db.query(MicroscopicImage).filter(MicroscopicImage.is_deleted == False)  # noqa: E712
    if current_user.role.name != ROLE_SUPER_ADMIN and current_user.laboratory_id is not None:
        q = q.filter(MicroscopicImage.laboratory_id == current_user.laboratory_id)
    if sample_id is not None:
        q = q.filter(MicroscopicImage.sample_id == sample_id)
    if project_id is not None:
        q = q.filter(MicroscopicImage.project_id == project_id)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(MicroscopicImage.image_code.ilike(term), MicroscopicImage.original_filename.ilike(term), MicroscopicImage.microscope_model.ilike(term)))

    total = q.count()
    items = q.order_by(MicroscopicImage.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [_serialize_image(i) for i in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.get("/{image_id}")
def get_image(
    image_id: int,
    current_user: User = Depends(require_permission("images:read")),
    db: Session = Depends(get_db),
):
    img = db.query(MicroscopicImage).filter(MicroscopicImage.id == image_id, MicroscopicImage.is_deleted == False).first()  # noqa: E712
    if not img:
        raise HTTPException(status_code=404, detail="Image not found")
    check_project_access(current_user, img.uploaded_by_id, img.laboratory_id)
    return _serialize_image(img)


@router.get("/{image_id}/file")
def serve_image_file(image_id: int, db: Session = Depends(get_db)):
    img = db.query(MicroscopicImage).filter(MicroscopicImage.id == image_id, MicroscopicImage.is_deleted == False).first()  # noqa: E712
    if not img or not Path(img.file_path).is_file():
        raise HTTPException(status_code=404, detail="Image file not found on disk")
    path = Path(img.file_path)
    # Convert TIFF to browser-friendly PNG preview on the fly if requested by <img>
    if path.suffix.lower() in (".tif", ".tiff"):
        preview = path.with_suffix(".preview.png")
        if not preview.is_file():
            with Image.open(path) as pil:
                pil.convert("RGB").save(preview, format="PNG")
        return FileResponse(str(preview), media_type="image/png")
    return FileResponse(str(path), media_type=img.mime_type or "image/png")


@router.put("/{image_id}")
def update_image_metadata(
    image_id: int,
    payload: ImageMetadataUpdate,
    request: Request,
    current_user: User = Depends(require_permission("images:upload")),
    db: Session = Depends(get_db),
):
    img = db.query(MicroscopicImage).filter(MicroscopicImage.id == image_id, MicroscopicImage.is_deleted == False).first()  # noqa: E712
    if not img:
        raise HTTPException(status_code=404, detail="Image not found")
    check_project_access(current_user, img.uploaded_by_id, img.laboratory_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(img, k, v)
    db.commit()
    db.refresh(img)
    log_audit(db, "IMAGE_UPDATED", "microscopic_image", img.id, current_user, ip_address=get_client_ip(request))
    return _serialize_image(img)


@router.delete("/{image_id}", response_model=MessageResponse)
def delete_image(
    image_id: int,
    request: Request,
    current_user: User = Depends(require_permission("images:delete")),
    db: Session = Depends(get_db),
):
    img = db.query(MicroscopicImage).filter(MicroscopicImage.id == image_id, MicroscopicImage.is_deleted == False).first()  # noqa: E712
    if not img:
        raise HTTPException(status_code=404, detail="Image not found")
    check_project_access(current_user, img.uploaded_by_id, img.laboratory_id)
    img.is_deleted = True
    img.deleted_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "IMAGE_DELETED", "microscopic_image", image_id, current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Image deleted successfully")
