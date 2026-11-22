"""Projects API routes."""
import uuid
from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from database.connection import get_db
from utility.dependencies import get_current_user_async
from database.models.user import User
from backend.projects.schema import CreateProjectRequest, UpdateProjectRequest, ProjectResponse
from backend.projects.controller import (
    list_projects_controller,
    get_project_controller,
    create_project_controller,
    update_project_controller,
    delete_project_controller,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=List[ProjectResponse], status_code=status.HTTP_200_OK)
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """List all active projects for the authenticated user."""
    return await list_projects_controller(current_user.id, db)


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    data: CreateProjectRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Create a new SEO project workspace."""
    return await create_project_controller(current_user.id, data, db)


@router.get("/{project_id}", response_model=ProjectResponse, status_code=status.HTTP_200_OK)
async def get_project(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Get a single project by ID."""
    return await get_project_controller(project_id, current_user.id, db)


@router.put("/{project_id}", response_model=ProjectResponse, status_code=status.HTTP_200_OK)
async def update_project(
    project_id: uuid.UUID,
    data: UpdateProjectRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Update project name or description."""
    return await update_project_controller(project_id, current_user.id, data, db)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Soft-delete a project (sets is_active=False)."""
    await delete_project_controller(project_id, current_user.id, db)
    return None
