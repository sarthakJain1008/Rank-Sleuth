"""Reports controller (thin wrapper — logic lives in service)."""
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from backend.reports.schema import DomainReportResponse
from backend.reports.service import ReportService


async def get_domain_report_controller(
    domain_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> DomainReportResponse:
    service = ReportService(db)
    return await service.generate_report(domain_id, owner_id)
