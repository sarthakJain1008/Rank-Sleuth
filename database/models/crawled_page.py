import uuid
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Integer, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class CrawledPage(Base):
    """A single page that was fetched and parsed during a crawl job."""
    __tablename__ = "crawled_pages"
    __table_args__ = (
        Index("ix_crawled_pages_domain_id", "domain_id"),
        Index("ix_crawled_pages_crawl_job_id", "crawl_job_id"),
        Index("ix_crawled_pages_url", "url"),
    )

    id                  = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    domain_id           = Column(UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    crawl_job_id        = Column(UUID(as_uuid=True), ForeignKey("crawl_jobs.id", ondelete="SET NULL"), nullable=True)
    url                 = Column(Text, nullable=False)
    canonical_url       = Column(Text, nullable=True)
    http_status         = Column(Integer, nullable=True)
    page_title          = Column(Text, nullable=True)
    meta_description    = Column(Text, nullable=True)
    h1                  = Column(Text, nullable=True)
    h2_list             = Column(JSONB, nullable=True)
    h3_list             = Column(JSONB, nullable=True)
    robots_directives   = Column(String(100), nullable=True)
    canonical_issues    = Column(Boolean, default=False)
    is_indexable        = Column(Boolean, default=True)
    language            = Column(String(20), nullable=True)
    page_size_bytes     = Column(Integer, nullable=True)
    response_time_ms    = Column(Integer, nullable=True)
    internal_links      = Column(JSONB, nullable=True)
    external_links      = Column(JSONB, nullable=True)
    images_missing_alt  = Column(Integer, default=0)
    structured_data     = Column(JSONB, nullable=True)
    crawl_depth         = Column(Integer, default=0)
    crawled_at          = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    domain   = relationship("Domain", back_populates="crawled_pages")
    crawl_job = relationship("CrawlJob", back_populates="crawled_pages")
