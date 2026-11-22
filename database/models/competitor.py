import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database.base import Base


class Competitor(Base):
    """A competitor domain tracked within a project."""
    __tablename__ = "competitors"
    __table_args__ = (
        Index("ix_competitors_project_id", "project_id"),
    )

    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    project_id   = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    domain       = Column(String(255), nullable=False)
    display_name = Column(String(255), nullable=True)
    added_at     = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    project = relationship("Project", back_populates="competitors")
