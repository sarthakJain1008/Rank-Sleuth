"""Competitors service."""
import uuid
from typing import List
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database.models.competitor import Competitor
from database.models.project import Project
from database.models.ranking_position import RankingPosition
from database.models.domain import Domain
from backend.competitors.schema import AddCompetitorRequest, KeywordGapItem


class CompetitorService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _assert_project_owner(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> Project:
        result = await self.db.execute(
            select(Project).where(
                Project.id == project_id,
                Project.owner_id == owner_id,
                Project.is_active == True,
            )
        )
        project = result.scalar_one_or_none()
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
        return project

    async def list_competitors(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> List[Competitor]:
        await self._assert_project_owner(project_id, owner_id)
        result = await self.db.execute(
            select(Competitor)
            .where(Competitor.project_id == project_id)
            .order_by(Competitor.added_at.desc())
        )
        return result.scalars().all()

    async def add_competitor(
        self, project_id: uuid.UUID, owner_id: uuid.UUID, data: AddCompetitorRequest
    ) -> Competitor:
        await self._assert_project_owner(project_id, owner_id)
        import re
        domain = data.domain.strip().lower()
        domain = re.sub(r"^https?://", "", domain).split("/")[0]
        # Duplicate check
        existing = await self.db.execute(
            select(Competitor).where(
                Competitor.project_id == project_id, Competitor.domain == domain
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"'{domain}' is already a tracked competitor.",
            )
        competitor = Competitor(
            project_id=project_id,
            domain=domain,
            display_name=data.display_name or domain,
        )
        self.db.add(competitor)
        await self.db.commit()
        await self.db.refresh(competitor)
        return competitor

    async def remove_competitor(
        self, project_id: uuid.UUID, competitor_id: uuid.UUID, owner_id: uuid.UUID
    ) -> None:
        await self._assert_project_owner(project_id, owner_id)
        result = await self.db.execute(
            select(Competitor).where(
                Competitor.id == competitor_id, Competitor.project_id == project_id
            )
        )
        comp = result.scalar_one_or_none()
        if not comp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Competitor not found.")
        await self.db.delete(comp)
        await self.db.commit()

    async def get_keyword_gap(
        self,
        project_id: uuid.UUID,
        target_domain_id: uuid.UUID,
        competitor_domain: str,
        owner_id: uuid.UUID,
    ) -> List[KeywordGapItem]:
        """
        Compare keyword positions between target domain and a competitor.
        Uses stored RankingPosition data — SERP observations only, not Google data.
        """
        await self._assert_project_owner(project_id, owner_id)

        # Get competitor domain record
        comp_result = await self.db.execute(
            select(Domain).where(Domain.project_id == project_id, Domain.domain == competitor_domain)
        )
        comp_domain = comp_result.scalar_one_or_none()
        if not comp_domain:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Competitor domain '{competitor_domain}' not found in this project.",
            )

        # Fetch target positions
        target_result = await self.db.execute(
            select(RankingPosition).where(RankingPosition.domain_id == target_domain_id)
        )
        target_positions = {rp.keyword_id: rp.position for rp in target_result.scalars().all()}

        # Fetch competitor positions
        comp_pos_result = await self.db.execute(
            select(RankingPosition).where(RankingPosition.domain_id == comp_domain.id)
        )
        comp_positions = {rp.keyword_id: rp.position for rp in comp_pos_result.scalars().all()}

        all_keywords = set(target_positions.keys()) | set(comp_positions.keys())
        gaps: List[KeywordGapItem] = []

        for kid in all_keywords:
            tp = target_positions.get(kid)
            cp = comp_positions.get(kid)
            if tp is not None and cp is not None:
                opp = "you_rank_better" if tp < cp else "competitor_ranks_better"
            elif tp is None:
                opp = "only_competitor"
            else:
                opp = "only_you"
            gaps.append(KeywordGapItem(
                keyword=str(kid),   # replaced with text in controller
                target_position=tp,
                competitor_position=cp,
                opportunity_type=opp,
            ))

        return gaps
