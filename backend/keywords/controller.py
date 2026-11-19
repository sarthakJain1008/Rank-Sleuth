from typing import List
from sqlalchemy.orm import Session
from backend.keywords.schema import (
    AddKeywordRequest,
    AddRankSnapshotRequest,
    KeywordResponse,
    RankSnapshotResponse,
)
from backend.keywords.service import KeywordService


def list_keywords_controller(site_id: int, user_id: int, db: Session) -> List[KeywordResponse]:
    service = KeywordService(db)
    return service.list_keywords(site_id, user_id)


def add_keyword_controller(site_id: int, user_id: int, data: AddKeywordRequest, db: Session) -> KeywordResponse:
    service = KeywordService(db)
    kw = service.add_keyword(site_id, user_id, data)
    return KeywordResponse.model_validate(kw)


def delete_keyword_controller(site_id: int, keyword_id: int, user_id: int, db: Session) -> None:
    service = KeywordService(db)
    service.delete_keyword(site_id, keyword_id, user_id)


def add_snapshot_controller(
    site_id: int,
    keyword_id: int,
    user_id: int,
    data: AddRankSnapshotRequest,
    db: Session
) -> RankSnapshotResponse:
    service = KeywordService(db)
    snapshot = service.add_snapshot(site_id, keyword_id, user_id, data)
    return RankSnapshotResponse.model_validate(snapshot)


def get_history_controller(
    site_id: int,
    keyword_id: int,
    user_id: int,
    limit: int,
    db: Session
) -> List[RankSnapshotResponse]:
    service = KeywordService(db)
    snaps = service.get_history(site_id, keyword_id, user_id, limit=limit)
    return [RankSnapshotResponse.model_validate(s) for s in snaps]
