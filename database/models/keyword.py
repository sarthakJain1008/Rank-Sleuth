from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from database.base import Base


class Keyword(Base):
    """
    Represents a search query/keyword tracked for a specific site.
    """
    __tablename__ = "keywords"

    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False, index=True)
    keyword_text = Column(String(500), nullable=False, index=True)
    check_frequency = Column(String(20), default="daily", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
