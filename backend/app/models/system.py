from typing import List, Optional
from sqlalchemy import Boolean, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base
from app.models.base import SoftDeleteMixin, TimestampMixin


# 15. demo_datasets
class DemoDataset(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "demo_datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sample_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category_focus: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )  # Sphere, Fragment, Fibre, Film, Foam, Mixed
    source_label: Mapped[str] = mapped_column(String(120), default="DEMO DATA", nullable=False)
    magnification: Mapped[str] = mapped_column(String(50), default="40x", nullable=False)
    scale_um_per_px: Mapped[Optional[float]] = mapped_column(Float, default=1.25, nullable=True)
    original_image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    detection_image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mask_image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    overlay_image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    combined_overlay_path: Mapped[str] = mapped_column(String(500), nullable=False)
    width_px: Mapped[int] = mapped_column(Integer, default=640, nullable=False)
    height_px: Mapped[int] = mapped_column(Integer, default=480, nullable=False)
    precomputed_boxes_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    precomputed_class_counts_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    precomputed_pixel_counts_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    precomputed_area_um2_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    results: Mapped[List["DemoResult"]] = relationship(
        back_populates="demo_dataset", cascade="all, delete-orphan"
    )


# 16. demo_results
class DemoResult(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "demo_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    result_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    demo_dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("demo_datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    executed_by_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    data_label: Mapped[str] = mapped_column(String(30), default="DEMO DATA", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="completed", nullable=False)
    total_particles: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    class_counts_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    pixel_counts_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    area_um2_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    boxes_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    avg_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    processing_time_ms: Mapped[float] = mapped_column(Float, default=18.5, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    demo_dataset: Mapped["DemoDataset"] = relationship(back_populates="results", lazy="selectin")
    executed_by = relationship("User", lazy="selectin")


# 17. reports
class Report(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    report_type: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True
    )  # pdf | csv
    data_mode: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )  # live | demo
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    analysis_job_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("analysis_jobs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    demo_result_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("demo_results.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("research_projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    laboratory_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("laboratories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    generated_by_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    generated_by = relationship("User", lazy="selectin")
    project = relationship("ResearchProject", lazy="selectin")


# 18. audit_logs
class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    user_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    resource_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    details_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="success", nullable=False)

    user = relationship("User", lazy="selectin")
