import re
from typing import List
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from repository.site_repository import SiteRepository
from backend.sites.schema import CreateSiteRequest, UpdateSiteRequest
from database.models.site import Site


class SiteService:
    def __init__(self, db: Session):
        self.site_repo = SiteRepository(db)

    def _clean_domain(self, raw_domain: str) -> str:
        domain = raw_domain.strip().lower()
        # Strip protocol
        domain = re.sub(r"^https?://", "", domain)
        # Strip trailing slash or path
        domain = domain.split("/")[0]
        return domain

    def list_sites(self, user_id: int) -> List[Site]:
        return self.site_repo.get_all_by_user(user_id)

    def get_site(self, site_id: int, user_id: int) -> Site:
        site = self.site_repo.get_by_id(site_id, user_id)
        if not site:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Site not found."
            )
        return site

    def create_site(self, user_id: int, data: CreateSiteRequest) -> Site:
        cleaned_domain = self._clean_domain(data.domain)
        if not cleaned_domain:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Domain cannot be empty."
            )

        if self.site_repo.exists_for_user(user_id, cleaned_domain):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"You are already tracking '{cleaned_domain}'."
            )

        return self.site_repo.create(
            user_id=user_id,
            domain=cleaned_domain,
            display_name=data.display_name or cleaned_domain,
        )

    def update_site(self, site_id: int, user_id: int, data: UpdateSiteRequest) -> Site:
        site = self.get_site(site_id, user_id)
        return self.site_repo.update(
            site,
            display_name=data.display_name,
            gsc_property_url=data.gsc_property_url
        )

    def delete_site(self, site_id: int, user_id: int) -> None:
        site = self.get_site(site_id, user_id)
        self.site_repo.soft_delete(site)
