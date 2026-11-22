"""Projects controller — thin bridge between routes and service."""
import uuid
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from backend.projects.schema import CreateProjectRequest, UpdateProjectRequest, ProjectResponse
from backend.projects.service import ProjectService


async def list_projects_controller(owner_id: uuid.UUID, db: AsyncSession) -> List[ProjectResponse]:
    service = ProjectService(db)
    projects = await service.list_projects(owner_id)
    result = []
    for p in projects:
        count = await service.get_domain_count(p.id)
        resp = ProjectResponse.model_validate(p)
        resp.domain_count = count
        result.append(resp)
    return result


async def get_project_controller(
    project_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> ProjectResponse:
    service = ProjectService(db)
    p = await service.get_project(project_id, owner_id)
    count = await service.get_domain_count(p.id)
    resp = ProjectResponse.model_validate(p)
    resp.domain_count = count
    return resp


async def create_project_controller(
    owner_id: uuid.UUID, data: CreateProjectRequest, db: AsyncSession
) -> ProjectResponse:
    service = ProjectService(db)
    p = await service.create_project(owner_id, data)
    resp = ProjectResponse.model_validate(p)
    resp.domain_count = 0
    return resp


async def update_project_controller(
    project_id: uuid.UUID, owner_id: uuid.UUID, data: UpdateProjectRequest, db: AsyncSession
) -> ProjectResponse:
    service = ProjectService(db)
    p = await service.update_project(project_id, owner_id, data)
    count = await service.get_domain_count(p.id)
    resp = ProjectResponse.model_validate(p)
    resp.domain_count = count
    return resp


async def delete_project_controller(
    project_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> None:
    service = ProjectService(db)
    await service.delete_project(project_id, owner_id)
