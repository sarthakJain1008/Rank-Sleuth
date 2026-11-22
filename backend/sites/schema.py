from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class CreateSiteRequest(BaseModel):
    domain: str
    display_name: Optional[str] = None


class UpdateSiteRequest(BaseModel):
    display_name: Optional[str] = None
    gsc_property_url: Optional[str] = None


class SiteResponse(BaseModel):
    id: int
    user_id: int
    domain: str
    display_name: Optional[str]
    gsc_property_url: Optional[str]
    is_active: bool
    created_at: Optional[datetime]

    class Config:
        from_attributes = True
