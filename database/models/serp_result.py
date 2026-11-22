import uuid
import enum
from sqlalchemy import Column, String, Boolean, Integer, Text, ForeignKey, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from database.base import Base


class SerpResultType(str, enum.Enum):
    organic          = "organic"
    paid             = "paid"
    featured_snippet = "featured_snippet"
    local_pack       = "local_pack"
    image_pack       = "image_pack"
    video            = "video"
    knowledge_panel  = "knowledge_panel"
    other            = "other"


class SerpResult(Base):
    """One organic/paid/featured result entry within a SERP snapshot."""
    __tablename__ = "serp_results"
    __table_args__ = (
        Index("ix_serp_results_snapshot_id", "snapshot_id"),
        Index("ix_serp_results_domain", "domain"),
    )

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    snapshot_id = Column(UUID(as_uuid=True), ForeignKey("serp_snapshots.id", ondelete="CASCADE"), nullable=False)
    position    = Column(Integer, nullable=False)
    result_type = Column(Enum(SerpResultType), default=SerpResultType.organic, nullable=False)
    url         = Column(Text, nullable=True)
    domain      = Column(String(255), nullable=True, index=True)
    title       = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    is_paid     = Column(Boolean, default=False)
    extra       = Column(JSONB, nullable=True)

    # Relationships
    snapshot = relationship("SerpSnapshot", back_populates="serp_results")
