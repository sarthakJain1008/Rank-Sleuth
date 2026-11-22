"""Pydantic schemas for Domains API."""
import uuid
from typing import Optional, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field


class CreateDomainRequest(BaseModel):
    domain: str = Field(..., min_length=3, max_length=255, examples=["example.com"])
    display_name: Optional[str] = Field(None, max_length=255)
    is_target: bool = Field(True, description="True = your site, False = competitor")
    country: Optional[str] = Field(None, max_length=10, examples=["IN", "US"])
    language: Optional[str] = Field(None, max_length=10, examples=["en"])


class UpdateDomainRequest(BaseModel):
    display_name: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None


class DomainResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    domain: str
    display_name: Optional[str]
    is_target: bool
    country: Optional[str]
    language: Optional[str]
    last_crawled_at: Optional[datetime]
    last_analyzed_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class AnalyzeDomainResponse(BaseModel):
    domain_id: uuid.UUID
    domain: str
    status: str
    message: str
    pagespeed: Optional[Dict[str, Any]] = None
    robots_txt_found: Optional[bool] = None
    sitemap_found: Optional[bool] = None
