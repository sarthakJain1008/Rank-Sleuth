"""Rankings service — query and store SERP ranking data."""
import uuid
from typing import List, Optional
from datetime import datetime
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database.models.ranking_history import RankingHistory, ChangeType, DeviceType
from database.models.ranking_position import RankingPosition, PositionType
from database.models.domain import Domain
from database.models.keyword import Keyword
from database.models.project import Project


class RankingsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _assert_domain_access(self, domain_id: uuid.UUID, owner_id: uuid.UUID) -> Domain:
        result = await self.db.execute(
            select(Domain)
            .join(Project, Domain.project_id == Project.id)
            .where(Domain.id == domain_id, Project.owner_id == owner_id)
        )
        domain = result.scalar_one_or_none()
        if not domain:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Domain not found.")
        return domain

    async def get_ranking_history(
        self,
        domain_id: uuid.UUID,
        owner_id: uuid.UUID,
        keyword_id: Optional[uuid.UUID] = None,
        limit: int = 100,
    ) -> List[RankingHistory]:
        await self._assert_domain_access(domain_id, owner_id)
        q = select(RankingHistory).where(RankingHistory.domain_id == domain_id)
        if keyword_id:
            q = q.where(RankingHistory.keyword_id == keyword_id)
        q = q.order_by(RankingHistory.checked_at.desc()).limit(limit)
        result = await self.db.execute(q)
        return result.scalars().all()

    async def get_current_positions(
        self, domain_id: uuid.UUID, owner_id: uuid.UUID
    ) -> List[RankingPosition]:
        await self._assert_domain_access(domain_id, owner_id)
        result = await self.db.execute(
            select(RankingPosition)
            .where(RankingPosition.domain_id == domain_id)
            .order_by(RankingPosition.position.asc())
        )
        return result.scalars().all()

    async def upsert_position(
        self,
        domain_id: uuid.UUID,
        keyword_id: uuid.UUID,
        position: Optional[int],
        ranking_url: Optional[str],
        country: str,
        language: str,
        device: str,
        provider: str,
        snapshot_id: Optional[uuid.UUID] = None,
    ) -> RankingPosition:
        """Upsert the current position and append to history."""
        device_enum = DeviceType(device)
        # Look up existing current position
        result = await self.db.execute(
            select(RankingPosition).where(
                RankingPosition.domain_id == domain_id,
                RankingPosition.keyword_id == keyword_id,
                RankingPosition.country == country,
                RankingPosition.language == language,
                RankingPosition.device == device_enum,
            )
        )
        existing: Optional[RankingPosition] = result.scalar_one_or_none()
        previous_position = existing.position if existing else None

        # Determine change type
        if previous_position is None and position is None:
            change_type = ChangeType.stable
        elif previous_position is None:
            change_type = ChangeType.new
        elif position is None:
            change_type = ChangeType.lost
        elif position < previous_position:
            change_type = ChangeType.improved
        elif position > previous_position:
            change_type = ChangeType.declined
        else:
            change_type = ChangeType.stable

        # Upsert current position
        if existing:
            existing.position = position
            existing.ranking_url = ranking_url
            existing.snapshot_id = snapshot_id
            existing.checked_at = datetime.utcnow()
        else:
            existing = RankingPosition(
                domain_id=domain_id,
                keyword_id=keyword_id,
                snapshot_id=snapshot_id,
                ranking_url=ranking_url,
                position=position,
                position_type=PositionType.organic,
                country=country,
                language=language,
                device=device_enum,
                provider=provider,
            )
            self.db.add(existing)

        # Append history record
        history = RankingHistory(
            domain_id=domain_id,
            keyword_id=keyword_id,
            snapshot_id=snapshot_id,
            ranking_url=ranking_url,
            position=position,
            previous_position=previous_position,
            change_type=change_type,
            country=country,
            language=language,
            device=device_enum,
            provider=provider,
        )
        self.db.add(history)
        await self.db.commit()
        await self.db.refresh(existing)
        return existing
