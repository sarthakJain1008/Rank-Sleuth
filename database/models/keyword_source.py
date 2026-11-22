import uuid
import enum
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Enum, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class KeywordSourceType(str, enum.Enum):
    content_analysis  = "content_analysis"
    serp_observation  = "serp_observation"
    provider_dataset  = "provider_dataset"
    user_added        = "user_added"
    competitor_ranked = "competitor_ranked"
    related_query     = "related_query"


class KeywordClassification(str, enum.Enum):
    discovered        = "discovered"
    candidate         = "candidate"
    verified_ranking  = "verified_ranking"
    historical        = "historical"
    competitor_only   = "competitor_only"


class KeywordSource(Base):
    """Records how and where a keyword was discovered."""
    __tablename__ = "keyword_sources"
    __table_args__ = (
        Index("ix_keyword_sources_keyword_id", "keyword_id"),
        Index("ix_keyword_sources_domain_id", "domain_id"),
    )

    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    keyword_id     = Column(UUID(as_uuid=True), ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False)
    domain_id      = Column(UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    source_type    = Column(Enum(KeywordSourceType), nullable=False)
    classification = Column(Enum(KeywordClassification), nullable=False)
    source_url     = Column(Text, nullable=True)
    notes          = Column(Text, nullable=True)
    discovered_at  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    keyword = relationship("Keyword", back_populates="sources")
    domain  = relationship("Domain", back_populates="keyword_sources")
