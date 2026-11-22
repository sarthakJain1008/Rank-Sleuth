"""Reports controller and routes."""
import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from database.connection import get_db
from utility.dependencies import get_current_user_async
from database.models.user import User
from backend.reports.schema import DomainReportResponse
from backend.reports.service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/domain/{domain_id}", response_model=DomainReportResponse, status_code=status.HTTP_200_OK)
async def get_domain_report(
    domain_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_async),
):
    """
    Generate a full SEO report for a domain.
    Includes keyword summary, 30-day visibility trend, top rankings, and latest audit.
    Traffic estimates are approximations — NOT sourced from Google Analytics or Search Console.
    Visibility score is a RankScope estimate — NOT an official Google metric.
    """
    service = ReportService(db)
    return await service.generate_report(domain_id, current_user.id)
