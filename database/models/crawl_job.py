import uuid
import enum
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class CrawlStatus(str, enum.Enum):
    pending   = "pending"
    running   = "running"
    completed = "completed"
    failed    = "failed"
    cancelled = "cancelled"


class CrawlJob(Base):
    """Tracks a crawl job executed by a Celery worker."""
    __tablename__ = "crawl_jobs"
    __table_args__ = (
        Index("ix_crawl_jobs_domain_id", "domain_id"),
        Index("ix_crawl_jobs_status", "status"),
    )

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    domain_id       = Column(UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    status          = Column(Enum(CrawlStatus), default=CrawlStatus.pending, nullable=False)
    celery_task_id  = Column(String(255), nullable=True, index=True)
    pages_found     = Column(Integer, default=0)
    pages_crawled   = Column(Integer, default=0)
    pages_failed    = Column(Integer, default=0)
    max_pages       = Column(Integer, default=500)
    max_depth       = Column(Integer, default=5)
    error_message   = Column(Text, nullable=True)
    config          = Column(JSONB, nullable=True)
    started_at      = Column(DateTime(timezone=True), nullable=True)
    completed_at    = Column(DateTime(timezone=True), nullable=True)
    created_at      = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    domain          = relationship("Domain", back_populates="crawl_jobs")
    crawled_pages   = relationship("CrawledPage", back_populates="crawl_job", lazy="selectin")
