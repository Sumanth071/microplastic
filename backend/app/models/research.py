from datetime import date
from typing import List, Optional
from sqlalchemy import Date, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base
from app.models.base import SoftDeleteMixin, TimestampMixin


# 6. research_projects
class ResearchProject(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "research_projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(250), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    study_area: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    water_body_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(
        String(40), default="active", nullable=False, index=True
    )  # active, completed, archived
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    laboratory_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("laboratories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    laboratory = relationship("Laboratory", back_populates="projects", lazy="selectin")
    owner = relationship("User", lazy="selectin")
    samples: Mapped[List["Sample"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


# 7. samples
class Sample(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sample_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_type: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )  # Marine Water, Freshwater, Sediment, Tap Water, Soil
    collection_location: Mapped[Optional[str]] = mapped_column(String(250), nullable=True)
    collection_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    depth_meters: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    volume_liters: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    filter_pore_size_um: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    preservation_method: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    status: Mapped[str] = mapped_column(
        String(40), default="registered", nullable=False, index=True
    )  # registered, imaged, analyzed, verified

    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    laboratory_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("laboratories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    project: Mapped["ResearchProject"] = relationship(back_populates="samples", lazy="selectin")
    laboratory = relationship("Laboratory", lazy="selectin")
    created_by = relationship("User", lazy="selectin")
    images: Mapped[List["MicroscopicImage"]] = relationship(
        back_populates="sample", cascade="all, delete-orphan"
    )


# 8. microscopic_images
class MicroscopicImage(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "microscopic_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    image_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    width_px: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height_px: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    magnification: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    microscope_model: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    illumination_mode: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    # Physical scale calibration in micrometers per pixel (um/px).
    # MUST be provided to convert pixel area to physical um^2!
    scale_um_per_px: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ground_truth_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    sample_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("samples.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    laboratory_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("laboratories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    uploaded_by_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    sample: Mapped["Sample"] = relationship(back_populates="images", lazy="selectin")
    project = relationship("ResearchProject", lazy="selectin")
    uploaded_by = relationship("User", lazy="selectin")
