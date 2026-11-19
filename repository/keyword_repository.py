from typing import Optional, List
from sqlalchemy.orm import Session
from database.models.keyword import Keyword


class KeywordRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all_by_site(self, site_id: int) -> List[Keyword]:
        return self.db.query(Keyword).filter(Keyword.site_id == site_id, Keyword.is_active == True).order_by(Keyword.created_at.desc()).all()

    def get_by_id(self, keyword_id: int, site_id: int) -> Optional[Keyword]:
        return self.db.query(Keyword).filter(
            Keyword.id == keyword_id,
            Keyword.site_id == site_id,
            Keyword.is_active == True
        ).first()

    def exists_in_site(self, site_id: int, keyword_text: str) -> bool:
        return self.db.query(Keyword).filter(
            Keyword.site_id == site_id,
            Keyword.keyword_text == keyword_text.strip(),
            Keyword.is_active == True
        ).first() is not None

    def create(self, site_id: int, keyword_text: str, check_frequency: str = "daily") -> Keyword:
        keyword = Keyword(
            site_id=site_id,
            keyword_text=keyword_text.strip(),
            check_frequency=check_frequency,
        )
        self.db.add(keyword)
        self.db.commit()
        self.db.refresh(keyword)
        return keyword

    def soft_delete(self, keyword: Keyword) -> None:
        keyword.is_active = False
        self.db.commit()
