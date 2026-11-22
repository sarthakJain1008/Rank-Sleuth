"""Projects service — CRUD against the projects table (async SQLAlchemy)."""
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from database.models.project import Project
from database.models.domain import Domain
from backend.projects.schema import CreateProjectRequest, UpdateProjectRequest


class ProjectService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_projects(self, owner_id: uuid.UUID) -> List[Project]:
        result = await self.db.execute(
            select(Project)
            .where(Project.owner_id == owner_id, Project.is_active == True)
            .order_by(Project.created_at.desc())
        )
        return result.scalars().all()

    async def get_project(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> Project:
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

    async def create_project(self, owner_id: uuid.UUID, data: CreateProjectRequest) -> Project:
        project = Project(
            owner_id=owner_id,
            name=data.name.strip(),
            description=data.description,
        )
        self.db.add(project)
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def update_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID, data: UpdateProjectRequest
    ) -> Project:
        project = await self.get_project(project_id, owner_id)
        if data.name is not None:
            project.name = data.name.strip()
        if data.description is not None:
            project.description = data.description
        if data.is_active is not None:
            project.is_active = data.is_active
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def delete_project(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        project = await self.get_project(project_id, owner_id)
        project.is_active = False
        await self.db.commit()

    async def get_domain_count(self, project_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.count(Domain.id)).where(Domain.project_id == project_id)
        )
        return result.scalar_one() or 0
