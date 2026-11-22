"""Competitors API routes."""
import uuid
from typing import List
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from database.connection import get_db
from utility.dependencies import get_current_user_async
from database.models.user import User
from backend.competitors.schema import (
    AddCompetitorRequest,
    CompetitorResponse,
    KeywordGapResponse,
)
from backend.competitors.controller import (
    list_competitors_controller,
    add_competitor_controller,
    remove_competitor_controller,
    keyword_gap_controller,
)

router = APIRouter(prefix="/projects/{project_id}/competitors", tags=["Competitors"])


@router.get("", response_model=List[CompetitorResponse], status_code=status.HTTP_200_OK)
async def list_competitors(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """List all tracked competitors for a project."""
    return await list_competitors_controller(project_id, current_user.id, db)


@router.post("", response_model=CompetitorResponse, status_code=status.HTTP_201_CREATED)
async def add_competitor(
    project_id: uuid.UUID,
    data: AddCompetitorRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Add a competitor domain to track."""
    return await add_competitor_controller(project_id, current_user.id, data, db)


@router.delete("/{competitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_competitor(
    project_id: uuid.UUID,
    competitor_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Remove a competitor from a project."""
    await remove_competitor_controller(project_id, competitor_id, current_user.id, db)
    return None


@router.get("/keyword-gap", response_model=KeywordGapResponse, status_code=status.HTTP_200_OK)
async def keyword_gap(
    project_id: uuid.UUID,
    target_domain_id: uuid.UUID = Query(..., description="UUID of your target domain"),
    competitor_domain: str = Query(..., description="Competitor domain string, e.g. competitor.com"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """
    Compare keyword rankings between your domain and a competitor.
    Rankings are SERP observations — not sourced from Google Search Console or Analytics.
    """
    return await keyword_gap_controller(
        project_id, target_domain_id, competitor_domain, current_user.id, db
    )
