"""Pydantic schemas for Audits API."""
import uuid
from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field


class RunAuditRequest(BaseModel):
    domain_id: uuid.UUID
    max_pages: int = Field(50, ge=1, le=500, description="Max pages to crawl")
    include_pagespeed: bool = Field(True, description="Fetch PageSpeed Insights for homepage")


class AuditIssueResponse(BaseModel):
    id: uuid.UUID
    issue_type: str
    severity: str
    affected_url: Optional[str]
    title: str
    description: Optional[str]
    recommendation: Optional[str]

    model_config = {"from_attributes": True}


class AuditResponse(BaseModel):
    id: uuid.UUID
    domain_id: uuid.UUID
    status: str
    pages_audited: int
    overall_score: Optional[float]
    score_breakdown: Optional[Dict[str, Any]]
    pagespeed_data: Optional[Dict[str, Any]]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    issues: List[AuditIssueResponse] = []
    note: str = "overall_score is a RankScope-computed score (0–100). NOT an official Google score."

    model_config = {"from_attributes": True}
