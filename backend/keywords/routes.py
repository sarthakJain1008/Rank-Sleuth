from typing import List
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session
from database.connection import get_db
from utility.dependencies import get_current_user
from database.models.user import User
from backend.keywords.schema import (
    AddKeywordRequest,
    AddRankSnapshotRequest,
    KeywordResponse,
    RankSnapshotResponse,
)
from backend.keywords.controller import (
    list_keywords_controller,
    add_keyword_controller,
    delete_keyword_controller,
    add_snapshot_controller,
    get_history_controller,
)

router = APIRouter(
    prefix="/sites/{site_id}/keywords",
    tags=["Keywords"],
)


@router.get("", response_model=List[KeywordResponse], status_code=status.HTTP_200_OK)
def list_keywords(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all tracked keywords for a site."""
    return list_keywords_controller(site_id, current_user.id, db)


@router.post("", response_model=KeywordResponse, status_code=status.HTTP_201_CREATED)
def add_keyword(
    site_id: int,
    data: AddKeywordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a new keyword to track for this site."""
    return add_keyword_controller(site_id, current_user.id, data, db)


@router.delete("/{keyword_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_keyword(
    site_id: int,
    keyword_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a tracked keyword."""
    delete_keyword_controller(site_id, keyword_id, current_user.id, db)
    return None


@router.post("/{keyword_id}/snapshots", response_model=RankSnapshotResponse, status_code=status.HTTP_201_CREATED)
def add_snapshot(
    site_id: int,
    keyword_id: int,
    data: AddRankSnapshotRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Log or record a ranking snapshot for a keyword."""
    return add_snapshot_controller(site_id, keyword_id, current_user.id, data, db)


@router.get("/{keyword_id}/history", response_model=List[RankSnapshotResponse], status_code=status.HTTP_200_OK)
def get_history(
    site_id: int,
    keyword_id: int,
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Fetch recent ranking snapshot history for a keyword."""
    return get_history_controller(site_id, keyword_id, current_user.id, limit, db)
