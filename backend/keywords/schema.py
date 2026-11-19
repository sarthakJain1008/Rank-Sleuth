from typing import Optional
from datetime import date, datetime
from pydantic import BaseModel, Field


class AddKeywordRequest(BaseModel):
    keyword_text: str = Field(..., min_length=1)
    check_frequency: str = Field(default="daily")


class KeywordResponse(BaseModel):
    id: int
    site_id: int
    keyword_text: str
    check_frequency: str
    is_active: bool
    created_at: Optional[datetime]
    latest_position: Optional[float] = None
    latest_impressions: Optional[int] = None
    latest_clicks: Optional[int] = None

    class Config:
        from_attributes = True


class AddRankSnapshotRequest(BaseModel):
    snapshot_date: Optional[date] = None
    position: Optional[float] = None
    impressions: Optional[int] = None
    clicks: Optional[int] = None
    ctr: Optional[float] = None
    source: str = Field(default="manual")


class RankSnapshotResponse(BaseModel):
    id: int
    keyword_id: int
    snapshot_date: date
    position: Optional[float]
    impressions: Optional[int]
    clicks: Optional[int]
    ctr: Optional[float]
    source: str
    created_at: Optional[datetime]

    class Config:
        from_attributes = True
