"""Domains API routes — nested under /projects/{project_id}/domains."""
import uuid
from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from database.connection import get_db
from utility.dependencies import get_current_user_async
from database.models.user import User
from backend.domains.schema import CreateDomainRequest, UpdateDomainRequest, DomainResponse
from backend.domains.controller import (
    list_domains_controller,
    add_domain_controller,
    get_domain_controller,
    update_domain_controller,
    delete_domain_controller,
)

router = APIRouter(prefix="/projects/{project_id}/domains", tags=["Domains"])


@router.get("", response_model=List[DomainResponse], status_code=status.HTTP_200_OK)
async def list_domains(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """List all domains (target + competitors) in a project."""
    return await list_domains_controller(project_id, current_user.id, db)


@router.post("", response_model=DomainResponse, status_code=status.HTTP_201_CREATED)
async def add_domain(
    project_id: uuid.UUID,
    data: CreateDomainRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Add a domain to track (set is_target=False for competitors)."""
    return await add_domain_controller(project_id, current_user.id, data, db)


@router.get("/{domain_id}", response_model=DomainResponse, status_code=status.HTTP_200_OK)
async def get_domain(
    project_id: uuid.UUID,
    domain_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Get a single domain by ID."""
    return await get_domain_controller(project_id, domain_id, current_user.id, db)


@router.put("/{domain_id}", response_model=DomainResponse, status_code=status.HTTP_200_OK)
async def update_domain(
    project_id: uuid.UUID,
    domain_id: uuid.UUID,
    data: UpdateDomainRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Update domain metadata."""
    return await update_domain_controller(project_id, domain_id, current_user.id, data, db)


@router.delete("/{domain_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_domain(
    project_id: uuid.UUID,
    domain_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Remove a domain from a project."""
    await delete_domain_controller(project_id, domain_id, current_user.id, db)
    return None
