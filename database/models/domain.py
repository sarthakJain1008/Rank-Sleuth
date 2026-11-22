import uuid
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Integer, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class Domain(Base):
    """A tracked web domain within a project."""
    __tablename__ = "domains"
    __table_args__ = (
        Index("ix_domains_project_id", "project_id"),
        Index("ix_domains_domain", "domain"),
    )

    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    project_id       = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    domain           = Column(String(255), nullable=False)
    display_name     = Column(String(255), nullable=True)
    is_target        = Column(Boolean, default=True, nullable=False)
    country          = Column(String(10), nullable=True)
    language         = Column(String(10), nullable=True)
    last_crawled_at  = Column(DateTime(timezone=True), nullable=True)
    last_analyzed_at = Column(DateTime(timezone=True), nullable=True)
    meta             = Column(JSONB, nullable=True)
    created_at       = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at       = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    project             = relationship("Project", back_populates="domains")
    crawl_jobs          = relationship("CrawlJob", back_populates="domain", lazy="selectin")
    crawled_pages       = relationship("CrawledPage", back_populates="domain", lazy="selectin")
    ranking_positions   = relationship("RankingPosition", back_populates="domain", lazy="selectin")
    ranking_history     = relationship("RankingHistory", back_populates="domain", lazy="selectin")
    seo_audits          = relationship("SeoAudit", back_populates="domain", lazy="selectin")
    traffic_estimates   = relationship("TrafficEstimate", back_populates="domain", lazy="selectin")
    backlinks           = relationship("Backlink", back_populates="domain", lazy="selectin")
    backlink_history    = relationship("BacklinkHistory", back_populates="domain", lazy="selectin")
    keyword_sources     = relationship("KeywordSource", back_populates="domain", lazy="selectin")
