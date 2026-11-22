"""Audits controller."""
import uuid
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from backend.audits.schema import RunAuditRequest, AuditResponse
from backend.audits.service import AuditService


async def run_audit_controller(
    data: RunAuditRequest, owner_id: uuid.UUID, db: AsyncSession
) -> AuditResponse:
    service = AuditService(db)
    audit = await service.run_audit(data, owner_id)
    return AuditResponse.model_validate(audit)


async def get_audit_controller(
    audit_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> AuditResponse:
    service = AuditService(db)
    audit = await service.get_audit(audit_id, owner_id)
    return AuditResponse.model_validate(audit)


async def list_audits_controller(
    domain_id: uuid.UUID, owner_id: uuid.UUID, db: AsyncSession
) -> List[AuditResponse]:
    service = AuditService(db)
    audits = await service.list_audits(domain_id, owner_id)
    return [AuditResponse.model_validate(a) for a in audits]
