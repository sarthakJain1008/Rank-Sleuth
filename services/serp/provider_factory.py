"""Factory for selecting and instantiating the correct SERP provider."""
import os

from .base import BaseSerpProvider
from .mock_provider import MockSerpProvider


def get_serp_provider(provider: str = "auto") -> BaseSerpProvider:
    """
    Returns the configured SERP provider.
    'auto' picks DataForSEO if configured, SerpApi if configured, else MockSerpProvider.
    """
    env = os.getenv("APP_ENV", "")

    if provider == "mock" or env == "test":
        return MockSerpProvider()

    if provider in ("dataforseo", "auto") and os.getenv("DATAFORSEO_LOGIN"):
        from .dataforseo import DataForSEOProvider
        return DataForSEOProvider()

    if provider == "serpapi" and os.getenv("SERPAPI_KEY"):
        from .serpapi import SerpApiProvider
        return SerpApiProvider()

    if provider == "auto":
        # Fallback in dev without credentials
        return MockSerpProvider()

    raise ValueError(f"Unknown or unconfigured provider: {provider!r}")
