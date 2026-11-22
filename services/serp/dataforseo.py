"""DataForSEO SERP provider."""
import os
import logging
from datetime import datetime, timezone
from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .base import BaseSerpProvider, SerpOrganicResult, SerpResponse

logger = logging.getLogger(__name__)

DATAFORSEO_ENDPOINT = "https://api.dataforseo.com/v3/serp/google/organic/live/advanced"


class ConfigurationError(Exception):
    pass


class DataForSEOProvider(BaseSerpProvider):
    """DataForSEO SERP provider using HTTPX with Basic Auth."""

    def __init__(self):
        self.login = os.getenv("DATAFORSEO_LOGIN", "")
        self.password = os.getenv("DATAFORSEO_PASSWORD", "")
        if not self.login:
            raise ConfigurationError(
                "DATAFORSEO_LOGIN environment variable is not set. "
                "Please configure your DataForSEO credentials."
            )

    def get_provider_name(self) -> str:
        return "dataforseo"

    def estimate_cost(self, num_requests: int) -> float:
        # DataForSEO charges ~$0.0075 per live advanced SERP task
        return num_requests * 0.0075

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
        payload = [
            {
                "keyword": keyword,
                "location_name": country,
                "language_name": language,
                "device": device,
                "depth": num_results,
            }
        ]
        if city:
            payload[0]["location_name"] = city

        logger.info(
            "DataForSEO search",
            extra={"keyword": keyword, "country": country, "device": device},
        )

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    DATAFORSEO_ENDPOINT,
                    auth=(self.login, self.password),
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"DataForSEO HTTP error: {e}")
            return SerpResponse(
                keyword=keyword,
                country=country,
                language=language,
                device=device,
                provider="dataforseo",
                total_results=None,
                organic_results=[],
                paid_results=[],
                cost_usd=None,
                fetched_at=datetime.now(timezone.utc),
                raw_response=None,
                success=False,
                error_message=str(e),
            )

        # Parse response
        organic_results = []
        paid_results = []
        total_results = None
        cost_usd = None

        try:
            task = data.get("tasks", [{}])[0]
            task_status_code = task.get("status_code", 0)
            if task_status_code != 20000:
                error_msg = task.get("status_message", "Unknown task error")
                return SerpResponse(
                    keyword=keyword,
                    country=country,
                    language=language,
                    device=device,
                    provider="dataforseo",
                    total_results=None,
                    organic_results=[],
                    paid_results=[],
                    cost_usd=None,
                    fetched_at=datetime.now(timezone.utc),
                    raw_response=data,
                    success=False,
                    error_message=error_msg,
                )

            result = task.get("result", [{}])[0] if task.get("result") else {}
            total_results = result.get("se_results_count")
            cost_usd = data.get("cost")

            items = result.get("items", []) or []
            for item in items:
                item_type = item.get("type", "")
                position = item.get("rank_absolute", 0)
                url = item.get("url", "")
                domain = item.get("domain", "")
                title = item.get("title", "")
                description = item.get("description", "")

                if item_type == "organic":
                    organic_results.append(
                        SerpOrganicResult(
                            position=position,
                            url=url,
                            domain=domain,
                            title=title,
                            description=description,
                            is_paid=False,
                            result_type="organic",
                            extra={k: v for k, v in item.items() if k not in ("url", "domain", "title", "description", "rank_absolute", "type")},
                        )
                    )
                elif item_type == "paid":
                    paid_results.append(
                        SerpOrganicResult(
                            position=position,
                            url=url,
                            domain=domain,
                            title=title,
                            description=description,
                            is_paid=True,
                            result_type="paid",
                        )
                    )
        except (KeyError, IndexError, TypeError) as e:
            logger.error(f"DataForSEO parse error: {e}")
            return SerpResponse(
                keyword=keyword,
                country=country,
                language=language,
                device=device,
                provider="dataforseo",
                total_results=None,
                organic_results=[],
                paid_results=[],
                cost_usd=None,
                fetched_at=datetime.now(timezone.utc),
                raw_response=data,
                success=False,
                error_message=f"Parse error: {e}",
            )

        logger.info(
            f"DataForSEO: got {len(organic_results)} organic, {len(paid_results)} paid for '{keyword}'"
        )

        return SerpResponse(
            keyword=keyword,
            country=country,
            language=language,
            device=device,
            provider="dataforseo",
            total_results=total_results,
            organic_results=organic_results,
            paid_results=paid_results,
            cost_usd=cost_usd,
            fetched_at=datetime.now(timezone.utc),
            raw_response=data,
            success=True,
        )
