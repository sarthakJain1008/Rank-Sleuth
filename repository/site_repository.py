from typing import Optional, List
from sqlalchemy.orm import Session
from database.models.site import Site


class SiteRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all_by_user(self, user_id: int) -> List[Site]:
        return self.db.query(Site).filter(Site.user_id == user_id, Site.is_active == True).order_by(Site.created_at.desc()).all()

    def get_by_id(self, site_id: int, user_id: int) -> Optional[Site]:
        return self.db.query(Site).filter(Site.id == site_id, Site.user_id == user_id, Site.is_active == True).first()

    def exists_for_user(self, user_id: int, domain: str) -> bool:
        return self.db.query(Site).filter(
            Site.user_id == user_id,
            Site.domain == domain,
            Site.is_active == True
        ).first() is not None

    def create(self, user_id: int, domain: str, display_name: Optional[str] = None) -> Site:
        site = Site(
            user_id=user_id,
            domain=domain,
            display_name=display_name or domain,
        )
        self.db.add(site)
        self.db.commit()
        self.db.refresh(site)
        return site

    def update(self, site: Site, **kwargs) -> Site:
        for key, value in kwargs.items():
            if hasattr(site, key) and value is not None:
                setattr(site, key, value)
        self.db.commit()
        self.db.refresh(site)
        return site

    def soft_delete(self, site: Site) -> None:
        site.is_active = False
        self.db.commit()
