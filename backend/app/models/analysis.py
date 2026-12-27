from typing import List, Optional
from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base
from app.models.base import SoftDeleteMixin, TimestampMixin


# 9. model_configurations
class ModelConfiguration(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "model_configurations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False, index=True)
    task_type: Mapped[str] = mapped_column(
        String(40), nullable=False, index=True
    )  # detection | segmentation
    architecture: Mapped[str] = mapped_column(String(150), nullable=False)
    version: Mapped[str] = mapped_column(String(50), default="1.0.0", nullable=False)
    weights_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    input_size: Mapped[int] = mapped_column(Integer, default=640, nullable=False)
    conf_threshold: Mapped[Optional[float]] = mapped_column(Float, default=0.25, nullable=True)
    iou_threshold: Mapped[Optional[float]] = mapped_column(Float, default=0.45, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    hyperparameters_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)


# 10. analysis_jobs
class AnalysisJob(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "analysis_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    mode: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )  # live | demo
    analysis_type: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True
    )  # detection | segmentation | combined
    status: Mapped[str] = mapped_column(
        String(30), default="pending", nullable=False, index=True
    )  # pending | processing | completed | failed | model_not_configured
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_step: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    processing_logs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    processing_time_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    conf_threshold: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    iou_threshold: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    image_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("microscopic_images.id", ondelete="CASCADE"), nullable=True, index=True
    )
    sample_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("samples.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("research_projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    laboratory_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("laboratories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    initiated_by_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    detection_model_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("model_configurations.id", ondelete="SET NULL"), nullable=True
    )
    segmentation_model_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("model_configurations.id", ondelete="SET NULL"), nullable=True
    )

    image = relationship("MicroscopicImage", lazy="selectin")
    sample = relationship("Sample", lazy="selectin")
    project = relationship("ResearchProject", lazy="selectin")
    initiated_by = relationship("User", lazy="selectin")
    detection_result: Mapped[Optional["DetectionResult"]] = relationship(
        back_populates="job", uselist=False, cascade="all, delete-orphan"
    )
    segmentation_result: Mapped[Optional["SegmentationResult"]] = relationship(
        back_populates="job", uselist=False, cascade="all, delete-orphan"
    )
    metrics: Mapped[List["AnalysisMetric"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


# 11. detection_results
class DetectionResult(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "detection_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    image_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("microscopic_images.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_name: Mapped[str] = mapped_column(String(150), nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), default="unknown", nullable=False)
    weights_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    conf_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    iou_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    annotated_image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    total_particles: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    class_counts_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    avg_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    processing_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    job: Mapped["AnalysisJob"] = relationship(back_populates="detection_result")
    particles: Mapped[List["DetectedParticle"]] = relationship(
        back_populates="detection_result", cascade="all, delete-orphan", lazy="selectin"
    )


# 12. detected_particles
class DetectedParticle(Base, TimestampMixin):
    __tablename__ = "detected_particles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    detection_result_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("detection_results.id", ondelete="CASCADE"), nullable=False, index=True
    )
    particle_index: Mapped[int] = mapped_column(Integer, nullable=False)
    class_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    class_id: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    x1: Mapped[float] = mapped_column(Float, nullable=False)
    y1: Mapped[float] = mapped_column(Float, nullable=False)
    x2: Mapped[float] = mapped_column(Float, nullable=False)
    y2: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_area_px: Mapped[float] = mapped_column(Float, nullable=False)
    mask_area_px: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    physical_area_um2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    equivalent_diameter_um: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    segmentation_iou_overlap: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    detection_result: Mapped["DetectionResult"] = relationship(back_populates="particles")


# 13. segmentation_results
class SegmentationResult(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "segmentation_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    image_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("microscopic_images.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_name: Mapped[str] = mapped_column(String(150), nullable=False)
    architecture: Mapped[str] = mapped_column(
        String(150), default="MNv4-Conv-M-FPN (P2 + Boundary-Aware)", nullable=False
    )
    model_version: Mapped[str] = mapped_column(String(50), default="unknown", nullable=False)
    weights_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    mask_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    overlay_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    combined_overlay_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    class_pixel_counts_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    class_area_percentages_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    class_physical_area_um2_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    total_foreground_pixels: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_image_pixels: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    foreground_ratio: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    processing_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    job: Mapped["AnalysisJob"] = relationship(back_populates="segmentation_result")


# 14. analysis_metrics
class AnalysisMetric(Base, TimestampMixin):
    __tablename__ = "analysis_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=True, index=True
    )
    model_config_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("model_configurations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    metric_scope: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True
    )  # detection | segmentation
    evaluation_status: Mapped[str] = mapped_column(
        String(30), default="NOT_EVALUATED", nullable=False
    )  # EVALUATED | NOT_EVALUATED
    dataset_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Detection metrics (null when not evaluated)
    precision: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    recall: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    f1_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    map_50: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    map_50_95: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Segmentation metrics (null when not evaluated)
    miou: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    dice_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    boundary_f1: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    per_class_metrics_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    confusion_matrix_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    job: Mapped[Optional["AnalysisJob"]] = relationship(back_populates="metrics")
    model_config = relationship("ModelConfiguration", lazy="selectin")
