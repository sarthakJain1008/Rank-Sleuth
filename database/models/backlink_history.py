import uuid
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class BacklinkHistory(Base):
    """Immutable log of backlink gained/lost events."""
    __tablename__ = "backlink_history"
    __table_args__ = (
        Index("ix_backlink_history_domain_id", "domain_id"),
        Index("ix_backlink_history_recorded_at", "recorded_at"),
    )

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    domain_id     = Column(UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    source_domain = Column(String(255), nullable=False)
    target_url    = Column(Text, nullable=False)
    event         = Column(String(10), nullable=False)   # "gained" | "lost"
    is_follow     = Column(Boolean, default=True)
    provider      = Column(String(50), nullable=False)
    recorded_at   = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    domain = relationship("Domain", back_populates="backlink_history")
