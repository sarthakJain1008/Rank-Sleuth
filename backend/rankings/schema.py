"""Pydantic schemas for Rankings API."""
import uuid
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class RankingHistoryResponse(BaseModel):
    id: uuid.UUID
    domain_id: uuid.UUID
    keyword_id: uuid.UUID
    keyword_text: Optional[str] = None
    ranking_url: Optional[str]
    position: Optional[int]
    previous_position: Optional[int]
    change_type: str
    country: str
    language: str
    device: str
    provider: str
    checked_at: datetime

    model_config = {"from_attributes": True}


class RankingPositionResponse(BaseModel):
    id: uuid.UUID
    domain_id: uuid.UUID
    keyword_id: uuid.UUID
    keyword_text: Optional[str] = None
    ranking_url: Optional[str]
    position: Optional[int]
    position_type: str
    country: str
    language: str
    device: str
    provider: str
    checked_at: datetime

    model_config = {"from_attributes": True}


class CheckRankingRequest(BaseModel):
    keyword_ids: List[uuid.UUID] = Field(..., description="List of keyword UUIDs to check rankings for")
    country: str = Field("IN", max_length=10)
    language: str = Field("en", max_length=10)
    device: str = Field("desktop", pattern="^(desktop|mobile|tablet)$")
    provider: str = Field("dataforseo", description="SERP data provider: dataforseo or serpapi")


class CheckRankingResponse(BaseModel):
    domain_id: uuid.UUID
    checked: int
    skipped: int
    errors: int
    message: str
