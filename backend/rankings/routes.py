"""Rankings API routes."""
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from database.connection import get_db
from utility.dependencies import get_current_user_async
from database.models.user import User
from backend.rankings.schema import RankingHistoryResponse, RankingPositionResponse
from backend.rankings.controller import get_history_controller, get_positions_controller

router = APIRouter(prefix="/domains/{domain_id}/rankings", tags=["Rankings"])


@router.get(
    "/history",
    response_model=List[RankingHistoryResponse],
    status_code=status.HTTP_200_OK,
)
async def get_ranking_history(
    domain_id: uuid.UUID,
    keyword_id: Optional[uuid.UUID] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """
    Retrieve ranking history for a domain.
    Optionally filter by keyword_id. Data sourced from SERP snapshots — not Google Search Console.
    """
    return await get_history_controller(domain_id, current_user.id, db, keyword_id, limit)


@router.get(
    "/current",
    response_model=List[RankingPositionResponse],
    status_code=status.HTTP_200_OK,
)
async def get_current_positions(
    domain_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """
    Retrieve the latest (current) keyword ranking positions for a domain.
    These are point-in-time SERP observations — not official Google data.
    """
    return await get_positions_controller(domain_id, current_user.id, db)
