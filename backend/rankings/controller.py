"""Rankings controller."""
import uuid
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from backend.rankings.schema import (
    RankingHistoryResponse,
    RankingPositionResponse,
    CheckRankingRequest,
    CheckRankingResponse,
)
from backend.rankings.service import RankingsService
from database.models.keyword import Keyword
from sqlalchemy import select


async def get_history_controller(
    domain_id: uuid.UUID,
    owner_id: uuid.UUID,
    db: AsyncSession,
    keyword_id: Optional[uuid.UUID] = None,
    limit: int = 100,
) -> List[RankingHistoryResponse]:
    service = RankingsService(db)
    rows = await service.get_ranking_history(domain_id, owner_id, keyword_id, limit)

    # Enrich with keyword text
    kw_cache: dict = {}
    result = []
    for r in rows:
        if r.keyword_id not in kw_cache:
            kw_result = await db.execute(
                select(Keyword).where(Keyword.id == r.keyword_id)
            )
            kw = kw_result.scalar_one_or_none()
            kw_cache[r.keyword_id] = kw.keyword if kw else None
        resp = RankingHistoryResponse.model_validate(r)
        resp.keyword_text = kw_cache[r.keyword_id]
        result.append(resp)
    return result


async def get_positions_controller(
    domain_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> List[RankingPositionResponse]:
    service = RankingsService(db)
    rows = await service.get_current_positions(domain_id, owner_id)

    kw_cache: dict = {}
    result = []
    for r in rows:
        if r.keyword_id not in kw_cache:
            kw_result = await db.execute(select(Keyword).where(Keyword.id == r.keyword_id))
            kw = kw_result.scalar_one_or_none()
            kw_cache[r.keyword_id] = kw.keyword if kw else None
        resp = RankingPositionResponse.model_validate(r)
        resp.keyword_text = kw_cache[r.keyword_id]
        result.append(resp)
    return result
