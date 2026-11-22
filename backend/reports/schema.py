"""Pydantic schemas for Reports API."""
import uuid
from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel


class KeywordSummary(BaseModel):
    total: int
    top3: int
    top10: int
    top20: int
    not_ranked: int
    avg_position: Optional[float]


class VisibilityTrendPoint(BaseModel):
    date: str
    score: float
    note: str = "Visibility score is a RankScope estimate, NOT an official Google metric."


class DomainReportResponse(BaseModel):
    domain_id: uuid.UUID
    domain: str
    generated_at: datetime
    keyword_summary: KeywordSummary
    visibility_trend: List[VisibilityTrendPoint]
    top_keywords: List[Dict[str, Any]]
    recent_audit: Optional[Dict[str, Any]]
    competitor_count: int
    disclaimer: str = (
        "Traffic estimates are approximations based on observed SERP data and are NOT "
        "sourced from Google Analytics or Search Console. Treat as directional only."
    )

    model_config = {"from_attributes": True}
