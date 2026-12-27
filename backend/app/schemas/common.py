from datetime import date, datetime
from typing import Any, Dict, Generic, List, Optional, TypeVar
from pydantic import BaseModel, ConfigDict, EmailStr, Field

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class MessageResponse(BaseModel):
    message: str
    detail: Optional[Dict[str, Any]] = None


# ---- Auth ----
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=200)
    password: str = Field(..., min_length=8, max_length=128)
    department: Optional[str] = None
    laboratory_id: Optional[int] = None


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    department: Optional[str] = None
    phone: Optional[str] = None
    is_active: bool
    role: str
    role_display_name: str
    laboratory_id: Optional[int] = None
    laboratory_name: Optional[str] = None
    permissions: List[str] = []
    created_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserSummary


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=200)
    password: str = Field(..., min_length=8, max_length=128)
    role_name: str
    laboratory_id: Optional[int] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    is_active: bool = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role_name: Optional[str] = None
    laboratory_id: Optional[int] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=8)


# ---- Laboratories ----
class LaboratoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    code: str = Field(..., min_length=2, max_length=50)
    institution: Optional[str] = None
    location: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    description: Optional[str] = None
    is_active: bool = True


class LaboratoryUpdate(BaseModel):
    name: Optional[str] = None
    institution: Optional[str] = None
    location: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


# ---- Projects ----
class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=250)
    project_code: Optional[str] = None
    description: Optional[str] = None
    study_area: Optional[str] = None
    water_body_type: Optional[str] = None
    status: str = "active"
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    laboratory_id: Optional[int] = None


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    study_area: Optional[str] = None
    water_body_type: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    laboratory_id: Optional[int] = None


# ---- Samples ----
class SampleCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    sample_code: Optional[str] = None
    project_id: int
    description: Optional[str] = None
    source_type: Optional[str] = None
    collection_location: Optional[str] = None
    collection_date: Optional[date] = None
    depth_meters: Optional[float] = None
    volume_liters: Optional[float] = None
    filter_pore_size_um: Optional[float] = None
    preservation_method: Optional[str] = None
    status: str = "registered"


class SampleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    source_type: Optional[str] = None
    collection_location: Optional[str] = None
    collection_date: Optional[date] = None
    depth_meters: Optional[float] = None
    volume_liters: Optional[float] = None
    filter_pore_size_um: Optional[float] = None
    preservation_method: Optional[str] = None
    status: Optional[str] = None


# ---- Images ----
class ImageMetadataUpdate(BaseModel):
    magnification: Optional[str] = None
    microscope_model: Optional[str] = None
    illumination_mode: Optional[str] = None
    scale_um_per_px: Optional[float] = None
    notes: Optional[str] = None
    ground_truth_json: Optional[Dict[str, Any]] = None


# ---- Model Configs ----
class ModelConfigCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    task_type: str  # detection | segmentation
    architecture: str
    version: str = "1.0.0"
    weights_path: Optional[str] = None
    input_size: int = 640
    conf_threshold: Optional[float] = 0.25
    iou_threshold: Optional[float] = 0.45
    is_active: bool = True
    description: Optional[str] = None
    hyperparameters_json: Optional[Dict[str, Any]] = None


class ModelConfigUpdate(BaseModel):
    name: Optional[str] = None
    architecture: Optional[str] = None
    version: Optional[str] = None
    weights_path: Optional[str] = None
    input_size: Optional[int] = None
    conf_threshold: Optional[float] = None
    iou_threshold: Optional[float] = None
    is_active: Optional[bool] = None
    description: Optional[str] = None
    hyperparameters_json: Optional[Dict[str, Any]] = None


# ---- Analysis ----
class RunAnalysisRequest(BaseModel):
    image_id: int
    conf_threshold: Optional[float] = Field(default=0.25, ge=0.01, le=0.99)
    iou_threshold: Optional[float] = Field(default=0.45, ge=0.05, le=0.95)
    detection_model_id: Optional[int] = None
    segmentation_model_id: Optional[int] = None
    engine: str = Field(default="auto", pattern="^(auto|trained|classical_cv)$")
    run_inline: bool = False


class RecordUpdateRequest(BaseModel):
    notes: Optional[str] = None


# ---- Demo ----
class DemoRunRequest(BaseModel):
    demo_dataset_id: int
    notes: Optional[str] = None


class DemoDatasetUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category_focus: Optional[str] = None
    magnification: Optional[str] = None
    scale_um_per_px: Optional[float] = None
    is_active: Optional[bool] = None


# ---- Reports ----
class ReportGenerateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=250)
    report_type: str = "pdf"  # pdf | csv
    data_mode: str = "demo"   # live | demo
    analysis_job_id: Optional[int] = None
    demo_result_id: Optional[int] = None
