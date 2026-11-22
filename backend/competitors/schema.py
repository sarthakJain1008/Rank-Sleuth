"""Pydantic schemas for Competitors API."""
import uuid
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class AddCompetitorRequest(BaseModel):
    domain: str = Field(..., min_length=3, max_length=255, examples=["competitor.com"])
    display_name: Optional[str] = Field(None, max_length=255)


class CompetitorResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    domain: str
    display_name: Optional[str]
    added_at: datetime

    model_config = {"from_attributes": True}


class KeywordGapItem(BaseModel):
    keyword: str
    target_position: Optional[int]
    competitor_position: Optional[int]
    opportunity_type: str   # "you_rank_better", "competitor_ranks_better", "only_competitor"


class KeywordGapResponse(BaseModel):
    target_domain: str
    competitor_domain: str
    total_keywords_analyzed: int
    gaps: List[KeywordGapItem]
    note: str = "Rankings sourced from stored SERP snapshots. Estimates only."
