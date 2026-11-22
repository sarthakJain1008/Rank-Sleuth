import uuid
import enum
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class JobType(str, enum.Enum):
    ranking_check     = "ranking_check"
    crawl             = "crawl"
    seo_audit         = "seo_audit"
    backlink_refresh  = "backlink_refresh"
    traffic_estimate  = "traffic_estimate"


class JobFrequency(str, enum.Enum):
    manual  = "manual"
    daily   = "daily"
    weekly  = "weekly"
    monthly = "monthly"


class ScheduledJob(Base):
    """Defines a recurring background job for a project."""
    __tablename__ = "scheduled_jobs"
    __table_args__ = (
        Index("ix_scheduled_jobs_project_id", "project_id"),
        Index("ix_scheduled_jobs_next_run_at", "next_run_at"),
    )

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    project_id  = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    job_type    = Column(Enum(JobType), nullable=False)
    frequency   = Column(Enum(JobFrequency), default=JobFrequency.manual, nullable=False)
    is_active   = Column(Boolean, default=True, nullable=False)
    config      = Column(JSONB, nullable=True)
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    project = relationship("Project", back_populates="scheduled_jobs")
