"""Competitors controller."""
import uuid
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database.models.keyword import Keyword
from backend.competitors.schema import (
    AddCompetitorRequest,
    CompetitorResponse,
    KeywordGapResponse,
    KeywordGapItem,
)
from backend.competitors.service import CompetitorService


async def list_competitors_controller(
    project_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> List[CompetitorResponse]:
    service = CompetitorService(db)
    comps = await service.list_competitors(project_id, owner_id)
    return [CompetitorResponse.model_validate(c) for c in comps]


async def add_competitor_controller(
    project_id: uuid.UUID, owner_id: uuid.UUID, data: AddCompetitorRequest, db: AsyncSession
) -> CompetitorResponse:
    service = CompetitorService(db)
    c = await service.add_competitor(project_id, owner_id, data)
    return CompetitorResponse.model_validate(c)


async def remove_competitor_controller(
    project_id: uuid.UUID, competitor_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> None:
    service = CompetitorService(db)
    await service.remove_competitor(project_id, competitor_id, owner_id)


async def keyword_gap_controller(
    project_id: uuid.UUID,
    target_domain_id: uuid.UUID,
    competitor_domain: str,
    owner_id: uuid.UUID,
    db: AsyncSession,
) -> KeywordGapResponse:
    service = CompetitorService(db)
    gaps = await service.get_keyword_gap(project_id, target_domain_id, competitor_domain, owner_id)

    # Enrich keyword text
    enriched: List[KeywordGapItem] = []
    for gap in gaps:
        try:
            kid = uuid.UUID(gap.keyword)
            kw_result = await db.execute(select(Keyword).where(Keyword.id == kid))
            kw = kw_result.scalar_one_or_none()
            kw_text = kw.keyword if kw else gap.keyword
        except ValueError:
            kw_text = gap.keyword
        enriched.append(KeywordGapItem(
            keyword=kw_text,
            target_position=gap.target_position,
            competitor_position=gap.competitor_position,
            opportunity_type=gap.opportunity_type,
        ))

    return KeywordGapResponse(
        target_domain=str(target_domain_id),
        competitor_domain=competitor_domain,
        total_keywords_analyzed=len(enriched),
        gaps=enriched,
    )
