"""Reports service — aggregate summary for a domain."""
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Any, Dict
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database.models.domain import Domain
from database.models.project import Project
from database.models.ranking_position import RankingPosition
from database.models.ranking_history import RankingHistory
from database.models.keyword import Keyword
from database.models.seo_audit import SeoAudit
from database.models.competitor import Competitor
from backend.reports.schema import (
    KeywordSummary,
    VisibilityTrendPoint,
    DomainReportResponse,
)


def _compute_visibility_score(positions: List[int]) -> float:
    """
    Simple visibility score: sum of (11 - position) / 10 for top-10 positions.
    Max = 100 if 10 keywords all rank #1.
    NOT an official Google metric.
    """
    total = 0.0
    for pos in positions:
        if pos and 1 <= pos <= 10:
            total += (11 - pos) / 10
    return round(min(100.0, total * 10), 1)


class ReportService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _assert_domain_access(self, domain_id: uuid.UUID, owner_id: uuid.UUID) -> Domain:
        result = await self.db.execute(
            select(Domain)
            .join(Project, Domain.project_id == Project.id)
            .where(Domain.id == domain_id, Project.owner_id == owner_id)
        )
        domain = result.scalar_one_or_none()
        if not domain:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Domain not found.")
        return domain

    async def generate_report(
        self, domain_id: uuid.UUID, owner_id: uuid.UUID
    ) -> DomainReportResponse:
        domain = await self._assert_domain_access(domain_id, owner_id)

        # --- Keyword summary ---
        pos_result = await self.db.execute(
            select(RankingPosition).where(RankingPosition.domain_id == domain_id)
        )
        positions_rows = pos_result.scalars().all()

        total = len(positions_rows)
        top3 = sum(1 for r in positions_rows if r.position and r.position <= 3)
        top10 = sum(1 for r in positions_rows if r.position and r.position <= 10)
        top20 = sum(1 for r in positions_rows if r.position and r.position <= 20)
        not_ranked = sum(1 for r in positions_rows if not r.position)
        positions_values = [r.position for r in positions_rows if r.position]
        avg_pos = round(sum(positions_values) / len(positions_values), 1) if positions_values else None

        kw_summary = KeywordSummary(
            total=total,
            top3=top3,
            top10=top10,
            top20=top20,
            not_ranked=not_ranked,
            avg_position=avg_pos,
        )

        # --- Visibility trend (last 30 days from history) ---
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        history_result = await self.db.execute(
            select(RankingHistory)
            .where(
                RankingHistory.domain_id == domain_id,
                RankingHistory.checked_at >= thirty_days_ago,
            )
            .order_by(RankingHistory.checked_at.asc())
        )
        history_rows = history_result.scalars().all()

        # Group by day
        daily: Dict[str, List[int]] = {}
        for row in history_rows:
            day = row.checked_at.strftime("%Y-%m-%d")
            if day not in daily:
                daily[day] = []
            if row.position:
                daily[day].append(row.position)

        visibility_trend: List[VisibilityTrendPoint] = []
        for day in sorted(daily.keys()):
            score = _compute_visibility_score(daily[day])
            visibility_trend.append(VisibilityTrendPoint(date=day, score=score))

        # --- Top keywords (top 10 by position) ---
        kw_cache: Dict[uuid.UUID, str] = {}
        top_rows = sorted(
            [r for r in positions_rows if r.position],
            key=lambda r: r.position,
        )[:10]
        top_keywords: List[Dict[str, Any]] = []
        for r in top_rows:
            if r.keyword_id not in kw_cache:
                kw_res = await self.db.execute(select(Keyword).where(Keyword.id == r.keyword_id))
                kw = kw_res.scalar_one_or_none()
                kw_cache[r.keyword_id] = kw.keyword if kw else str(r.keyword_id)
            top_keywords.append({
                "keyword": kw_cache[r.keyword_id],
                "position": r.position,
                "url": r.ranking_url,
                "device": r.device.value if hasattr(r.device, "value") else str(r.device),
                "checked_at": r.checked_at.isoformat() if r.checked_at else None,
            })

        # --- Most recent audit ---
        audit_result = await self.db.execute(
            select(SeoAudit)
            .where(SeoAudit.domain_id == domain_id)
            .order_by(SeoAudit.created_at.desc())
            .limit(1)
        )
        recent_audit = audit_result.scalar_one_or_none()
        audit_dict: Optional[Dict[str, Any]] = None
        if recent_audit:
            audit_dict = {
                "id": str(recent_audit.id),
                "status": recent_audit.status.value,
                "overall_score": recent_audit.overall_score,
                "pages_audited": recent_audit.pages_audited,
                "completed_at": recent_audit.completed_at.isoformat() if recent_audit.completed_at else None,
                "note": "overall_score is a RankScope-computed score. NOT an official Google metric.",
            }

        # --- Competitor count ---
        comp_result = await self.db.execute(
            select(func.count(Competitor.id)).where(
                Competitor.project_id == domain.project_id
            )
        )
        competitor_count = comp_result.scalar_one() or 0

        return DomainReportResponse(
            domain_id=domain.id,
            domain=domain.domain,
            generated_at=datetime.utcnow(),
            keyword_summary=kw_summary,
            visibility_trend=visibility_trend,
            top_keywords=top_keywords,
            recent_audit=audit_dict,
            competitor_count=competitor_count,
        )
