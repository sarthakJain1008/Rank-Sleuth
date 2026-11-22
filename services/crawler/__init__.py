# Lazy imports — only import heavy dependencies when explicitly needed
from .validator import validate_url_for_crawl

__all__ = ["validate_url_for_crawl"]


def get_fetcher():
    """Lazy import to avoid loading httpx at module level."""
    from .fetcher import PageFetcher
    return PageFetcher


def get_parser():
    """Lazy import to avoid loading BeautifulSoup at module level."""
    from .parser import PageParser
    return PageParser

