from typing import Optional, List
from datetime import date
from sqlalchemy.orm import Session
from database.models.rank_snapshot import RankSnapshot


class RankSnapshotRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_keyword(self, keyword_id: int, limit: int = 30) -> List[RankSnapshot]:
        return self.db.query(RankSnapshot).filter(
            RankSnapshot.keyword_id == keyword_id
        ).order_by(RankSnapshot.snapshot_date.desc()).limit(limit).all()

    def get_latest(self, keyword_id: int) -> Optional[RankSnapshot]:
        return self.db.query(RankSnapshot).filter(
            RankSnapshot.keyword_id == keyword_id
        ).order_by(RankSnapshot.snapshot_date.desc()).first()

    def create(
        self,
        keyword_id: int,
        snapshot_date: date,
        position: Optional[float] = None,
        impressions: Optional[int] = None,
        clicks: Optional[int] = None,
        ctr: Optional[float] = None,
        source: str = "manual",
    ) -> RankSnapshot:
        snapshot = RankSnapshot(
            keyword_id=keyword_id,
            snapshot_date=snapshot_date,
            position=position,
            impressions=impressions,
            clicks=clicks,
            ctr=ctr,
            source=source,
        )
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot
