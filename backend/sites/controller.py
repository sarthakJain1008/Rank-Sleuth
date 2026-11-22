from typing import List
from sqlalchemy.orm import Session
from backend.sites.schema import CreateSiteRequest, UpdateSiteRequest, SiteResponse
from backend.sites.service import SiteService


def list_sites_controller(user_id: int, db: Session) -> List[SiteResponse]:
    service = SiteService(db)
    sites = service.list_sites(user_id)
    return [SiteResponse.model_validate(s) for s in sites]


def get_site_controller(site_id: int, user_id: int, db: Session) -> SiteResponse:
    service = SiteService(db)
    site = service.get_site(site_id, user_id)
    return SiteResponse.model_validate(site)


def create_site_controller(user_id: int, data: CreateSiteRequest, db: Session) -> SiteResponse:
    service = SiteService(db)
    site = service.create_site(user_id, data)
    return SiteResponse.model_validate(site)


def update_site_controller(site_id: int, user_id: int, data: UpdateSiteRequest, db: Session) -> SiteResponse:
    service = SiteService(db)
    site = service.update_site(site_id, user_id, data)
    return SiteResponse.model_validate(site)


def delete_site_controller(site_id: int, user_id: int, db: Session) -> None:
    service = SiteService(db)
    service.delete_site(site_id, user_id)
