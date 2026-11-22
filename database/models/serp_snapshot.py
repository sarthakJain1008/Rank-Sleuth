import uuid
import enum
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class DeviceType(str, enum.Enum):
    desktop = "desktop"
    mobile  = "mobile"
    tablet  = "tablet"


class SerpSnapshot(Base):
    """A single SERP result snapshot for a keyword at a point in time."""
    __tablename__ = "serp_snapshots"
    __table_args__ = (
        Index("ix_serp_snapshots_keyword_id", "keyword_id"),
        Index("ix_serp_snapshots_fetched_at", "fetched_at"),
    )

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    keyword_id    = Column(UUID(as_uuid=True), ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False)
    provider      = Column(String(50), nullable=False)
    country       = Column(String(10), nullable=False)
    city          = Column(String(100), nullable=True)
    language      = Column(String(10), nullable=False)
    device        = Column(Enum(DeviceType), default=DeviceType.desktop, nullable=False)
    result_depth  = Column(Integer, default=10)
    total_results = Column(Integer, nullable=True)
    api_cost_usd  = Column(Float, nullable=True)
    raw_response  = Column(JSONB, nullable=True)
    fetched_at    = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    keyword           = relationship("Keyword", back_populates="serp_snapshots")
    serp_results      = relationship("SerpResult", back_populates="snapshot", lazy="selectin")
    ranking_positions = relationship("RankingPosition", back_populates="snapshot", lazy="selectin")
