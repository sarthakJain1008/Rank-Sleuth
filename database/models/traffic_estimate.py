import uuid
from sqlalchemy import Column, String, Boolean, Float, Integer, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class TrafficEstimate(Base):
    """Estimated organic traffic for a domain/keyword pair at a given position."""
    __tablename__ = "traffic_estimates"
    __table_args__ = (
        Index("ix_traffic_estimates_domain_id", "domain_id"),
        Index("ix_traffic_estimates_keyword_id", "keyword_id"),
    )

    id                  = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    domain_id           = Column(UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    keyword_id          = Column(UUID(as_uuid=True), ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False)
    country             = Column(String(10), nullable=False)
    device              = Column(String(20), nullable=False)
    position            = Column(Integer, nullable=False)
    search_volume       = Column(Integer, nullable=True)
    estimated_ctr       = Column(Float, nullable=True)
    estimated_clicks    = Column(Integer, nullable=True)
    ctr_model_version   = Column(String(50), nullable=True)
    is_estimate         = Column(Boolean, default=True, nullable=False)
    calculated_at       = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    domain  = relationship("Domain", back_populates="traffic_estimates")
    keyword = relationship("Keyword", back_populates="traffic_estimates")
