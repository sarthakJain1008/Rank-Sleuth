"""Pydantic schemas for Projects API."""
import uuid
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class CreateProjectRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200, examples=["My SEO Project"])
    description: Optional[str] = Field(None, max_length=1000)


class UpdateProjectRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ProjectResponse(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    domain_count: Optional[int] = 0

    model_config = {"from_attributes": True}
