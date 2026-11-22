import uuid
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class KeywordMetric(Base):
    """Volume, difficulty and CPC metrics for a keyword from a provider."""
    __tablename__ = "keyword_metrics"
    __table_args__ = (
        Index("ix_keyword_metrics_keyword_id", "keyword_id"),
    )

    id                  = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    keyword_id          = Column(UUID(as_uuid=True), ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False)
    provider            = Column(String(50), nullable=False)
    search_volume       = Column(Integer, nullable=True)
    competition         = Column(Float, nullable=True)
    keyword_difficulty  = Column(Integer, nullable=True)
    cpc_usd             = Column(Float, nullable=True)
    trend_data          = Column(JSONB, nullable=True)
    fetched_at          = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    keyword = relationship("Keyword", back_populates="metrics")
