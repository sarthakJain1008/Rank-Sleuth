from datetime import date
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from repository.site_repository import SiteRepository
from repository.keyword_repository import KeywordRepository
from repository.rank_snapshot_repository import RankSnapshotRepository
from backend.keywords.schema import AddKeywordRequest, AddRankSnapshotRequest, KeywordResponse
from database.models.keyword import Keyword
from database.models.rank_snapshot import RankSnapshot


class KeywordService:
    def __init__(self, db: Session):
        self.site_repo = SiteRepository(db)
        self.keyword_repo = KeywordRepository(db)
        self.snapshot_repo = RankSnapshotRepository(db)

    def _verify_site_ownership(self, site_id: int, user_id: int):
        site = self.site_repo.get_by_id(site_id, user_id)
        if not site:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Site not found."
            )
        return site

    def list_keywords(self, site_id: int, user_id: int) -> List[KeywordResponse]:
        self._verify_site_ownership(site_id, user_id)
        keywords = self.keyword_repo.get_all_by_site(site_id)
        results = []
        for kw in keywords:
            resp = KeywordResponse.model_validate(kw)
            latest = self.snapshot_repo.get_latest(kw.id)
            if latest:
                resp.latest_position = latest.position
                resp.latest_impressions = latest.impressions
                resp.latest_clicks = latest.clicks
            results.append(resp)
        return results

    def add_keyword(self, site_id: int, user_id: int, data: AddKeywordRequest) -> Keyword:
        self._verify_site_ownership(site_id, user_id)
        if self.keyword_repo.exists_in_site(site_id, data.keyword_text):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Keyword '{data.keyword_text}' is already being tracked for this site."
            )
        return self.keyword_repo.create(
            site_id=site_id,
            keyword_text=data.keyword_text,
            check_frequency=data.check_frequency,
        )

    def delete_keyword(self, site_id: int, keyword_id: int, user_id: int) -> None:
        self._verify_site_ownership(site_id, user_id)
        kw = self.keyword_repo.get_by_id(keyword_id, site_id)
        if not kw:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Keyword not found."
            )
        self.keyword_repo.soft_delete(kw)

    def add_snapshot(
        self,
        site_id: int,
        keyword_id: int,
        user_id: int,
        data: AddRankSnapshotRequest
    ) -> RankSnapshot:
        self._verify_site_ownership(site_id, user_id)
        kw = self.keyword_repo.get_by_id(keyword_id, site_id)
        if not kw:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Keyword not found."
            )

        snap_date = data.snapshot_date or date.today()
        ctr_val = data.ctr
        if ctr_val is None and data.impressions and data.clicks is not None and data.impressions > 0:
            ctr_val = round((data.clicks / data.impressions) * 100, 2)

        return self.snapshot_repo.create(
            keyword_id=keyword_id,
            snapshot_date=snap_date,
            position=data.position,
            impressions=data.impressions,
            clicks=data.clicks,
            ctr=ctr_val,
            source=data.source,
        )

    def get_history(self, site_id: int, keyword_id: int, user_id: int, limit: int = 30) -> List[RankSnapshot]:
        self._verify_site_ownership(site_id, user_id)
        kw = self.keyword_repo.get_by_id(keyword_id, site_id)
        if not kw:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Keyword not found."
            )
        return self.snapshot_repo.get_by_keyword(keyword_id, limit=limit)
