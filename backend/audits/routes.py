"""Audits API routes."""
import uuid
from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from database.connection import get_db
from utility.dependencies import get_current_user_async
from database.models.user import User
from backend.audits.schema import RunAuditRequest, AuditResponse
from backend.audits.controller import (
    run_audit_controller,
    get_audit_controller,
    list_audits_controller,
)

router = APIRouter(prefix="/audits", tags=["Audits"])


@router.post("", response_model=AuditResponse, status_code=status.HTTP_201_CREATED)
async def run_audit(
    data: RunAuditRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """
    Run a technical SEO audit on a domain.
    Crawls the homepage, checks robots.txt and sitemap.xml, runs PageSpeed Insights.
    overall_score is a RankScope-computed score (0–100) — NOT an official Google metric.
    """
    return await run_audit_controller(data, current_user.id, db)


@router.get("/domain/{domain_id}", response_model=List[AuditResponse], status_code=status.HTTP_200_OK)
async def list_audits(
    domain_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """List recent audits for a domain (most recent first)."""
    return await list_audits_controller(domain_id, current_user.id, db)


@router.get("/{audit_id}", response_model=AuditResponse, status_code=status.HTTP_200_OK)
async def get_audit(
    audit_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """Get a completed audit with all issues."""
    return await get_audit_controller(audit_id, current_user.id, db)
