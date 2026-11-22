"""HTTP page fetcher with robots.txt compliance and rate limiting."""
import asyncio
import logging
import time
from typing import Optional
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

from .validator import validate_url_for_crawl

logger = logging.getLogger(__name__)

USER_AGENT = "RankScopeBot/1.0 (+https://rankscope.io/bot)"


class RobotsTxtError(Exception):
    pass


class SSRFViolationError(Exception):
    pass


class PageFetcher:
    """
    Async HTTP fetcher that:
    - Validates URLs against SSRF before every request (including redirects)
    - Respects robots.txt (cached per domain)
    - Rate-limits requests
    """

    def __init__(self, rate_limit_rps: float = 2.0, timeout: int = 30):
        self.rate_limit_rps = rate_limit_rps
        self.min_interval = 1.0 / rate_limit_rps
        self.timeout = timeout
        self._last_request_time: dict[str, float] = {}  # domain -> timestamp
        self._robots_cache: dict[str, dict] = {}  # base_url -> parsed

    async def _rate_limit(self, domain: str) -> None:
        """Enforce per-domain rate limiting."""
        last = self._last_request_time.get(domain, 0.0)
        elapsed = time.monotonic() - last
        if elapsed < self.min_interval:
            await asyncio.sleep(self.min_interval - elapsed)
        self._last_request_time[domain] = time.monotonic()

    async def fetch_robots_txt(self, base_url: str) -> dict:
        """
        Fetches and parses robots.txt for the given base URL.

        Returns:
            {
                "disallowed_paths": list[str],
                "allowed_paths": list[str],
                "crawl_delay": Optional[float],
                "raw": str,
                "fetch_error": Optional[str],
            }
        """
        robots_url = urljoin(base_url, "/robots.txt")
        is_safe, reason = validate_url_for_crawl(robots_url)
        if not is_safe:
            return {
                "disallowed_paths": [],
                "allowed_paths": [],
                "crawl_delay": None,
                "raw": "",
                "fetch_error": f"SSRF validation failed: {reason}",
            }

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=False,
                headers={"User-Agent": USER_AGENT},
            ) as client:
                resp = await client.get(robots_url)
                raw = resp.text if resp.status_code == 200 else ""
        except Exception as e:
            logger.warning(f"Failed to fetch robots.txt for {base_url}: {e}")
            return {
                "disallowed_paths": [],
                "allowed_paths": [],
                "crawl_delay": None,
                "raw": "",
                "fetch_error": str(e),
            }

        rp = RobotFileParser()
        rp.set_url(robots_url)
        rp.parse(raw.splitlines())

        crawl_delay: Optional[float] = rp.crawl_delay(USER_AGENT)

        return {
            "disallowed_paths": [],  # RobotFileParser doesn't expose parsed lists directly
            "allowed_paths": [],
            "crawl_delay": crawl_delay,
            "raw": raw,
            "fetch_error": None,
            "_parser": rp,  # kept for can_fetch checks
        }

    def _is_allowed_by_robots(self, robots_data: dict, url: str) -> bool:
        """Check if URL is allowed per robots.txt."""
        rp = robots_data.get("_parser")
        if rp is None:
            return True
        return rp.can_fetch(USER_AGENT, url)

    async def fetch_page(self, url: str, check_robots: bool = True) -> dict:
        """
        Fetches a single page.

        Returns:
            {
                "url": str,
                "final_url": str,
                "status": int,
                "html": str,
                "headers": dict,
                "response_time_ms": float,
                "error": Optional[str],
            }

        Raises:
            SSRFViolationError: If URL resolves to a private/reserved IP.
        """
        is_safe, reason = validate_url_for_crawl(url)
        if not is_safe:
            raise SSRFViolationError(f"SSRF validation failed for {url!r}: {reason}")

        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        domain = parsed.netloc

        # Robots.txt check
        if check_robots:
            if base_url not in self._robots_cache:
                self._robots_cache[base_url] = await self.fetch_robots_txt(base_url)
            robots_data = self._robots_cache[base_url]

            # Respect crawl-delay from robots.txt
            crawl_delay = robots_data.get("crawl_delay")
            if crawl_delay:
                effective_min_interval = max(self.min_interval, float(crawl_delay))
            else:
                effective_min_interval = self.min_interval

            last = self._last_request_time.get(domain, 0.0)
            elapsed = time.monotonic() - last
            if elapsed < effective_min_interval:
                await asyncio.sleep(effective_min_interval - elapsed)
        else:
            await self._rate_limit(domain)

        if check_robots and not self._is_allowed_by_robots(
            self._robots_cache.get(base_url, {}), url
        ):
            return {
                "url": url,
                "final_url": url,
                "status": 0,
                "html": "",
                "headers": {},
                "response_time_ms": 0.0,
                "error": "Blocked by robots.txt",
            }

        self._last_request_time[domain] = time.monotonic()
        start_time = time.monotonic()

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
                max_redirects=5,
                headers={"User-Agent": USER_AGENT},
                event_hooks={
                    "response": [self._check_redirect_ssrf],
                },
            ) as client:
                response = await client.get(url)
                elapsed_ms = (time.monotonic() - start_time) * 1000

            return {
                "url": url,
                "final_url": str(response.url),
                "status": response.status_code,
                "html": response.text,
                "headers": dict(response.headers),
                "response_time_ms": round(elapsed_ms, 2),
                "error": None,
            }

        except SSRFViolationError:
            raise
        except Exception as e:
            elapsed_ms = (time.monotonic() - start_time) * 1000
            logger.error(f"Failed to fetch {url!r}: {e}")
            return {
                "url": url,
                "final_url": url,
                "status": 0,
                "html": "",
                "headers": {},
                "response_time_ms": round(elapsed_ms, 2),
                "error": str(e),
            }

    async def _check_redirect_ssrf(self, response: httpx.Response) -> None:
        """Event hook: validate every redirect destination for SSRF."""
        if response.is_redirect:
            location = response.headers.get("location", "")
            if location:
                is_safe, reason = validate_url_for_crawl(location)
                if not is_safe:
                    raise SSRFViolationError(
                        f"Redirect to {location!r} blocked: {reason}"
                    )
