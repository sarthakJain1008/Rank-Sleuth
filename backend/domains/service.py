"""Domains service — manage tracked domains within projects."""
import re
import uuid
from typing import List
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database.models.domain import Domain
from database.models.project import Project
from backend.domains.schema import CreateDomainRequest, UpdateDomainRequest


def _clean_domain(raw: str) -> str:
    d = raw.strip().lower()
    d = re.sub(r"^https?://", "", d)
    d = d.split("/")[0]
    return d


class DomainService:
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

    async def list_domains(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> List[Domain]:
        await self._assert_project_owner(project_id, owner_id)
        result = await self.db.execute(
            select(Domain).where(Domain.project_id == project_id).order_by(Domain.created_at.desc())
        )
        return result.scalars().all()

    async def get_domain(
        self, project_id: uuid.UUID, domain_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Domain:
        await self._assert_project_owner(project_id, owner_id)
        result = await self.db.execute(
            select(Domain).where(Domain.id == domain_id, Domain.project_id == project_id)
        )
        domain = result.scalar_one_or_none()
        if not domain:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Domain not found.")
        return domain

    async def add_domain(
        self, project_id: uuid.UUID, owner_id: uuid.UUID, data: CreateDomainRequest
    ) -> Domain:
        await self._assert_project_owner(project_id, owner_id)
        cleaned = _clean_domain(data.domain)
        if not cleaned:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid domain.")
        # Duplicate check
        existing = await self.db.execute(
            select(Domain).where(Domain.project_id == project_id, Domain.domain == cleaned)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"'{cleaned}' is already tracked in this project.",
            )
        domain = Domain(
            project_id=project_id,
            domain=cleaned,
            display_name=data.display_name or cleaned,
            is_target=data.is_target,
            country=data.country,
            language=data.language,
        )
        self.db.add(domain)
        await self.db.commit()
        await self.db.refresh(domain)
        return domain

    async def update_domain(
        self,
        project_id: uuid.UUID,
        domain_id: uuid.UUID,
        owner_id: uuid.UUID,
        data: UpdateDomainRequest,
    ) -> Domain:
        domain = await self.get_domain(project_id, domain_id, owner_id)
        if data.display_name is not None:
            domain.display_name = data.display_name
        if data.country is not None:
            domain.country = data.country
        if data.language is not None:
            domain.language = data.language
        await self.db.commit()
        await self.db.refresh(domain)
        return domain

    async def delete_domain(
        self, project_id: uuid.UUID, domain_id: uuid.UUID, owner_id: uuid.UUID
    ) -> None:
        domain = await self.get_domain(project_id, domain_id, owner_id)
        await self.db.delete(domain)
        await self.db.commit()
