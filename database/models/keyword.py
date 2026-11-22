import uuid
from sqlalchemy import Column, String, Text, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from database.base import Base


class Keyword(Base):
    """A unique keyword identified by its text, country, and language."""
    __tablename__ = "keywords"
    __table_args__ = (
        UniqueConstraint("keyword", "country", "language", name="uq_keyword_country_language"),
        Index("ix_keywords_keyword", "keyword"),
    )

    id       = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    keyword  = Column(Text, nullable=False)
    country  = Column(String(10), nullable=False)
    language = Column(String(10), nullable=False)

    # Relationships
    metrics           = relationship("KeywordMetric", back_populates="keyword", lazy="selectin")
    sources           = relationship("KeywordSource", back_populates="keyword", lazy="selectin")
    serp_snapshots    = relationship("SerpSnapshot", back_populates="keyword", lazy="selectin")
    ranking_positions = relationship("RankingPosition", back_populates="keyword", lazy="selectin")
    ranking_history   = relationship("RankingHistory", back_populates="keyword", lazy="selectin")
    traffic_estimates = relationship("TrafficEstimate", back_populates="keyword", lazy="selectin")
