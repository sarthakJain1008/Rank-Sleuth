"""SerpApi provider — secondary/fallback SERP provider."""
import os
import logging
from datetime import datetime, timezone
from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .base import BaseSerpProvider, SerpOrganicResult, SerpResponse

logger = logging.getLogger(__name__)

SERPAPI_ENDPOINT = "https://serpapi.com/search"


class SerpApiProvider(BaseSerpProvider):
    """SerpApi SERP provider."""

    def __init__(self):
        self.api_key = os.getenv("SERPAPI_KEY", "")
        if not self.api_key:
            raise ValueError("SERPAPI_KEY environment variable is not set.")

    def get_provider_name(self) -> str:
        return "serpapi"

    def estimate_cost(self, num_requests: int) -> float:
        # SerpApi ~$0.01 per search
        return num_requests * 0.01

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True,
    )
    async def search(
        self,
        keyword: str,
        country: str,
        language: str,
        device: str = "desktop",
        num_results: int = 100,
        city: Optional[str] = None,
    ) -> SerpResponse:
        params = {
            "q": keyword,
            "gl": country,
            "hl": language,
            "num": num_results,
            "api_key": self.api_key,
        }
        if device == "mobile":
            params["device"] = "mobile"

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(SERPAPI_ENDPOINT, params=params)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"SerpApi HTTP error: {e}")
            return SerpResponse(
                keyword=keyword,
                country=country,
                language=language,
                device=device,
                provider="serpapi",
                total_results=None,
                organic_results=[],
                paid_results=[],
                cost_usd=None,
                fetched_at=datetime.now(timezone.utc),
                raw_response=None,
                success=False,
                error_message=str(e),
            )

        organic_results = []
        paid_results = []

        for i, item in enumerate(data.get("organic_results", []), 1):
            organic_results.append(
                SerpOrganicResult(
                    position=item.get("position", i),
                    url=item.get("link", ""),
                    domain=item.get("displayed_link", "").split("/")[0],
                    title=item.get("title", ""),
                    description=item.get("snippet", ""),
                    is_paid=False,
                    result_type="organic",
                )
            )

        for i, item in enumerate(data.get("ads", []), 1):
            paid_results.append(
                SerpOrganicResult(
                    position=item.get("position", i),
                    url=item.get("link", ""),
                    domain=item.get("displayed_link", "").split("/")[0],
                    title=item.get("title", ""),
                    description=item.get("description", ""),
                    is_paid=True,
                    result_type="paid",
                )
            )

        total_results = None
        search_info = data.get("search_information", {})
        if search_info.get("total_results"):
            try:
                total_results = int(str(search_info["total_results"]).replace(",", ""))
            except (ValueError, TypeError):
                pass

        return SerpResponse(
            keyword=keyword,
            country=country,
            language=language,
            device=device,
            provider="serpapi",
            total_results=total_results,
            organic_results=organic_results,
            paid_results=paid_results,
            cost_usd=None,
            fetched_at=datetime.now(timezone.utc),
            raw_response=data,
            success=True,
        )
