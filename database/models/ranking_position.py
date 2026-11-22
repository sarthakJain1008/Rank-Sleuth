import uuid
import enum
from sqlalchemy import (
    Column, String, Integer, DateTime, ForeignKey, Enum, Text, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class PositionType(str, enum.Enum):
    organic          = "organic"
    paid             = "paid"
    featured_snippet = "featured_snippet"
    local_pack       = "local_pack"
    not_found        = "not_found"


class DeviceType(str, enum.Enum):
    desktop = "desktop"
    mobile  = "mobile"
    tablet  = "tablet"


class RankingPosition(Base):
    """Current (latest) ranking position for a domain/keyword pair."""
    __tablename__ = "ranking_positions"
    __table_args__ = (
        UniqueConstraint("domain_id", "keyword_id", "country", "language", "device",
                         name="uq_ranking_position"),
        Index("ix_ranking_positions_domain_id", "domain_id"),
        Index("ix_ranking_positions_keyword_id", "keyword_id"),
    )

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    domain_id     = Column(UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    keyword_id    = Column(UUID(as_uuid=True), ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False)
    snapshot_id   = Column(UUID(as_uuid=True), ForeignKey("serp_snapshots.id", ondelete="SET NULL"), nullable=True)
    ranking_url   = Column(Text, nullable=True)
    position      = Column(Integer, nullable=True)
    position_type = Column(Enum(PositionType), default=PositionType.organic, nullable=False)
    country       = Column(String(10), nullable=False)
    city          = Column(String(100), nullable=True)
    language      = Column(String(10), nullable=False)
    device        = Column(Enum(DeviceType), default=DeviceType.desktop, nullable=False)
    result_depth  = Column(Integer, default=10)
    provider      = Column(String(50), nullable=False)
    checked_at    = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    domain   = relationship("Domain", back_populates="ranking_positions")
    keyword  = relationship("Keyword", back_populates="ranking_positions")
    snapshot = relationship("SerpSnapshot", back_populates="ranking_positions")
