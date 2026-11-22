import uuid
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class Project(Base):
    """A workspace that groups domains, keywords, and competitors."""
    __tablename__ = "projects"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    owner_id    = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name        = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    is_active   = Column(Boolean, default=True, nullable=False)
    created_at  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at  = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    owner           = relationship("User", back_populates="projects")
    domains         = relationship("Domain", back_populates="project", lazy="selectin")
    competitors     = relationship("Competitor", back_populates="project", lazy="selectin")
    scheduled_jobs  = relationship("ScheduledJob", back_populates="project", lazy="selectin")
