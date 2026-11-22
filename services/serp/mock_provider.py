from datetime import datetime, timezone
from typing import List, Optional

from .base import BaseSerpProvider, SerpOrganicResult, SerpResponse


class MockSerpProvider(BaseSerpProvider):
    """Mock SERP provider for testing. Never calls any real API."""

    def __init__(self, mock_results: Optional[List[SerpOrganicResult]] = None):
        self.mock_results = mock_results if mock_results is not None else self._default_results()

    def _default_results(self) -> List[SerpOrganicResult]:
        return [
            SerpOrganicResult(
                position=i + 1,
                url=f"https://example{i}.com/page",
                domain=f"example{i}.com",
                title=f"Result {i + 1}",
                description=f"Description for result {i + 1}",
            )
            for i in range(20)
        ]

    async def search(
        self,
        keyword: str,
        country: str,
        language: str,
        device: str = "desktop",
        num_results: int = 100,
        city: Optional[str] = None,
    ) -> SerpResponse:
        return SerpResponse(
            keyword=keyword,
            country=country,
            language=language,
            device=device,
            provider="mock",
            total_results=1_000_000,
            organic_results=self.mock_results,
            paid_results=[],
            cost_usd=0.0,
            fetched_at=datetime.now(timezone.utc),
            raw_response=None,
            success=True,
        )

    def get_provider_name(self) -> str:
        return "mock"

    def estimate_cost(self, num_requests: int) -> float:
        return 0.0
