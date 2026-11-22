import uuid
from sqlalchemy import Column, String, Boolean, Float, Integer, DateTime, ForeignKey, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class ApiUsageLog(Base):
    """Tracks every external API call made by RankScope for cost accounting."""
    __tablename__ = "api_usage_logs"
    __table_args__ = (
        Index("ix_api_usage_logs_user_id", "user_id"),
        Index("ix_api_usage_logs_called_at", "called_at"),
        Index("ix_api_usage_logs_provider", "provider"),
    )

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    project_id      = Column(UUID(as_uuid=True), nullable=True)   # soft reference, no FK to allow orphans
    provider        = Column(String(50), nullable=False)
    endpoint        = Column(String(255), nullable=False)
    method          = Column(String(10), nullable=False)
    request_units   = Column(Integer, nullable=True)
    cost_usd        = Column(Float, nullable=True)
    http_status     = Column(Integer, nullable=True)
    success         = Column(Boolean, default=True, nullable=False)
    error_message   = Column(Text, nullable=True)
    request_summary = Column(JSONB, nullable=True)
    called_at       = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="api_usage_logs")
