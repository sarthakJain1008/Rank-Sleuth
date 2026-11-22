import uuid
import enum
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Enum, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class AuditStatus(str, enum.Enum):
    pending   = "pending"
    running   = "running"
    completed = "completed"
    failed    = "failed"


class SeoAudit(Base):
    """
    Technical SEO audit run for a domain.
    overall_score is a RankScope-computed score (0–100).
    It is NOT an official Google score of any kind.
    """
    __tablename__ = "seo_audits"
    __table_args__ = (
        Index("ix_seo_audits_domain_id", "domain_id"),
        Index("ix_seo_audits_status", "status"),
    )

    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    domain_id        = Column(UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    status           = Column(Enum(AuditStatus), default=AuditStatus.pending, nullable=False)
    celery_task_id   = Column(String(255), nullable=True, index=True)
    pages_audited    = Column(Integer, default=0)
    overall_score    = Column(Float, nullable=True)      # 0-100, NOT Google score
    score_breakdown  = Column(JSONB, nullable=True)
    pagespeed_data   = Column(JSONB, nullable=True)
    started_at       = Column(DateTime(timezone=True), nullable=True)
    completed_at     = Column(DateTime(timezone=True), nullable=True)
    created_at       = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    domain = relationship("Domain", back_populates="seo_audits")
    issues = relationship("AuditIssue", back_populates="audit", lazy="selectin")
