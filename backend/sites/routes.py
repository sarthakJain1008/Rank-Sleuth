from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from database.connection import get_db
from utility.dependencies import get_current_user
from database.models.user import User
from backend.sites.schema import CreateSiteRequest, UpdateSiteRequest, SiteResponse
from backend.sites.controller import (
    list_sites_controller,
    get_site_controller,
    create_site_controller,
    update_site_controller,
    delete_site_controller,
)

router = APIRouter(
    prefix="/sites",
    tags=["Sites"],
)


@router.get("", response_model=List[SiteResponse], status_code=status.HTTP_200_OK)
def list_sites(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all active tracked sites for the logged-in user."""
    return list_sites_controller(current_user.id, db)


@router.post("", response_model=SiteResponse, status_code=status.HTTP_201_CREATED)
def create_site(
    data: CreateSiteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a new website to track."""
    return create_site_controller(current_user.id, data, db)


@router.get("/{site_id}", response_model=SiteResponse, status_code=status.HTTP_200_OK)
def get_site(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get single site details."""
    return get_site_controller(site_id, current_user.id, db)


@router.put("/{site_id}", response_model=SiteResponse, status_code=status.HTTP_200_OK)
def update_site(
    site_id: int,
    data: UpdateSiteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update tracked site settings."""
    return update_site_controller(site_id, current_user.id, data, db)


@router.delete("/{site_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_site(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a tracked site."""
    delete_site_controller(site_id, current_user.id, db)
    return None
