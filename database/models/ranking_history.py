import uuid
import enum
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Enum, Text, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class ChangeType(str, enum.Enum):
    new      = "new"
    improved = "improved"
    declined = "declined"
    stable   = "stable"
    lost     = "lost"


class DeviceType(str, enum.Enum):
    desktop = "desktop"
    mobile  = "mobile"
    tablet  = "tablet"


class RankingHistory(Base):
    """Immutable record of every ranking check — never overwritten."""
    __tablename__ = "ranking_history"
    __table_args__ = (
        Index("ix_ranking_history_domain_id", "domain_id"),
        Index("ix_ranking_history_keyword_id", "keyword_id"),
        Index("ix_ranking_history_checked_at", "checked_at"),
    )

    id                = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    domain_id         = Column(UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    keyword_id        = Column(UUID(as_uuid=True), ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False)
    snapshot_id       = Column(UUID(as_uuid=True), ForeignKey("serp_snapshots.id", ondelete="SET NULL"), nullable=True)
    ranking_url       = Column(Text, nullable=True)
    position          = Column(Integer, nullable=True)
    previous_position = Column(Integer, nullable=True)
    change_type       = Column(Enum(ChangeType), nullable=False)
    country           = Column(String(10), nullable=False)
    city              = Column(String(100), nullable=True)
    language          = Column(String(10), nullable=False)
    device            = Column(Enum(DeviceType), default=DeviceType.desktop, nullable=False)
    result_depth      = Column(Integer, default=10)
    provider          = Column(String(50), nullable=False)
    checked_at        = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    domain   = relationship("Domain", back_populates="ranking_history")
    keyword  = relationship("Keyword", back_populates="ranking_history")
