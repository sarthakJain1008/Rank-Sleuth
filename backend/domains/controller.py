"""Domains controller."""
import uuid
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from backend.domains.schema import CreateDomainRequest, UpdateDomainRequest, DomainResponse
from backend.domains.service import DomainService


async def list_domains_controller(
    project_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> List[DomainResponse]:
    service = DomainService(db)
    domains = await service.list_domains(project_id, owner_id)
    return [DomainResponse.model_validate(d) for d in domains]


async def add_domain_controller(
    project_id: uuid.UUID, owner_id: uuid.UUID, data: CreateDomainRequest, db: AsyncSession
) -> DomainResponse:
    service = DomainService(db)
    d = await service.add_domain(project_id, owner_id, data)
    return DomainResponse.model_validate(d)


async def get_domain_controller(
    project_id: uuid.UUID, domain_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> DomainResponse:
    service = DomainService(db)
    d = await service.get_domain(project_id, domain_id, owner_id)
    return DomainResponse.model_validate(d)


async def update_domain_controller(
    project_id: uuid.UUID,
    domain_id: uuid.UUID,
    owner_id: uuid.UUID,
    data: UpdateDomainRequest,
    db: AsyncSession,
) -> DomainResponse:
    service = DomainService(db)
    d = await service.update_domain(project_id, domain_id, owner_id, data)
    return DomainResponse.model_validate(d)


async def delete_domain_controller(
    project_id: uuid.UUID, domain_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> None:
    service = DomainService(db)
    await service.delete_domain(project_id, domain_id, owner_id)
