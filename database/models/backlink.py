import uuid
from sqlalchemy import Column, String, Boolean, Integer, DateTime, ForeignKey, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class Backlink(Base):
    """A backlink pointing to a tracked domain."""
    __tablename__ = "backlinks"
    __table_args__ = (
        Index("ix_backlinks_domain_id", "domain_id"),
        Index("ix_backlinks_source_domain", "source_domain"),
    )

    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    domain_id        = Column(UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    source_url       = Column(Text, nullable=False)
    source_domain    = Column(String(255), nullable=False, index=True)
    target_url       = Column(Text, nullable=False)
    anchor_text      = Column(Text, nullable=True)
    is_follow        = Column(Boolean, default=True)
    is_image_link    = Column(Boolean, default=False)
    domain_rating    = Column(Integer, nullable=True)
    page_authority   = Column(Integer, nullable=True)
    provider         = Column(String(50), nullable=False)
    first_seen_at    = Column(DateTime(timezone=True), nullable=True)
    last_seen_at     = Column(DateTime(timezone=True), nullable=True)
    is_lost          = Column(Boolean, default=False)
    extra            = Column(JSONB, nullable=True)
    fetched_at       = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    domain = relationship("Domain", back_populates="backlinks")
