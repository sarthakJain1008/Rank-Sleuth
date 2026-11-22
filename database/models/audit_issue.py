import uuid
import enum
from sqlalchemy import Column, String, Text, ForeignKey, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from database.base import Base


class IssueSeverity(str, enum.Enum):
    critical = "critical"
    warning  = "warning"
    info     = "info"


class AuditIssue(Base):
    """An individual SEO issue found during an audit."""
    __tablename__ = "audit_issues"
    __table_args__ = (
        Index("ix_audit_issues_audit_id", "audit_id"),
        Index("ix_audit_issues_issue_type", "issue_type"),
        Index("ix_audit_issues_severity", "severity"),
    )

    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    audit_id       = Column(UUID(as_uuid=True), ForeignKey("seo_audits.id", ondelete="CASCADE"), nullable=False)
    issue_type     = Column(String(100), nullable=False, index=True)
    severity       = Column(Enum(IssueSeverity), nullable=False)
    affected_url   = Column(Text, nullable=True)
    title          = Column(Text, nullable=False)
    description    = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)
    extra          = Column(JSONB, nullable=True)

    # Relationships
    audit = relationship("SeoAudit", back_populates="issues")
