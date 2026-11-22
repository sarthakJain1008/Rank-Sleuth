from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey
from sqlalchemy.sql import func
from database.base import Base


class RankSnapshot(Base):
    """
    Stores historical ranking performance for a keyword on a specific date.
    Can be populated from Google Search Console, SERP scrapers, or manual logs.
    """
    __tablename__ = "rank_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    keyword_id = Column(Integer, ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False, index=True)
    snapshot_date = Column(Date, nullable=False, index=True)
    position = Column(Float, nullable=True)
    impressions = Column(Integer, nullable=True)
    clicks = Column(Integer, nullable=True)
    ctr = Column(Float, nullable=True)
    source = Column(String(50), default="manual", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
