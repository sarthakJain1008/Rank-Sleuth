from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime


@dataclass
class SerpOrganicResult:
    position: int
    url: str
    domain: str
    title: str
    description: str
    is_paid: bool = False
    result_type: str = "organic"
    extra: dict = field(default_factory=dict)


@dataclass
class SerpResponse:
    keyword: str
    country: str
    language: str
    device: str
    provider: str
    total_results: Optional[int]
    organic_results: List[SerpOrganicResult]
    paid_results: List[SerpOrganicResult]
    cost_usd: Optional[float]
    fetched_at: datetime
    raw_response: Optional[dict]
    success: bool
    error_message: Optional[str] = None


class BaseSerpProvider(ABC):
    @abstractmethod
    async def search(
        self,
        keyword: str,
        country: str,
        language: str,
        device: str = "desktop",
        num_results: int = 100,
        city: Optional[str] = None,
    ) -> SerpResponse:
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        pass

    @abstractmethod
    def estimate_cost(self, num_requests: int) -> float:
        pass
