"""HTML parser — extracts SEO-relevant fields from crawled pages."""
import json
import logging
import re
from typing import Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class PageParser:
    """Parses raw HTML into structured page data for SEO analysis."""

    def parse(
        self,
        url: str,
        html: str,
        status: int,
        response_time_ms: float,
        page_size_bytes: Optional[int] = None,
    ) -> dict:
        """
        Parses HTML using BeautifulSoup. Extracts all crawled_page fields.

        Returns a dict matching CrawledPage model fields.
        """
        result: dict = {
            "url": url,
            "http_status": status,
            "response_time_ms": response_time_ms,
            "page_size_bytes": page_size_bytes or (len(html.encode("utf-8")) if html else 0),
            "page_title": None,
            "meta_description": None,
            "h1": None,
            "h2_list": [],
            "h3_list": [],
            "robots_directives": None,
            "canonical_url": None,
            "canonical_issues": False,
            "is_indexable": True,
            "language": None,
            "internal_links": [],
            "external_links": [],
            "images_missing_alt": 0,
            "structured_data": [],
        }

        if not html or status not in range(200, 300):
            return result

        try:
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = BeautifulSoup(html, "html.parser")

        parsed_base = urlparse(url)
        base_domain = parsed_base.netloc

        # Page title
        title_tag = soup.find("title")
        if title_tag:
            result["page_title"] = title_tag.get_text(strip=True) or None

        # Meta description
        meta_desc = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
        if meta_desc:
            content = meta_desc.get("content", "")
            result["meta_description"] = content.strip() or None

        # Robots meta directives
        robots_meta = soup.find("meta", attrs={"name": re.compile("^robots$", re.I)})
        if robots_meta:
            directives = (robots_meta.get("content", "") or "").lower()
            result["robots_directives"] = directives
            if "noindex" in directives:
                result["is_indexable"] = False

        # Canonical URL
        canonical_tag = soup.find("link", attrs={"rel": lambda v: v and "canonical" in (v if isinstance(v, list) else [v])})
        if canonical_tag:
            canonical_href = canonical_tag.get("href", "").strip()
            if canonical_href:
                result["canonical_url"] = canonical_href
                # Canonical issue: canonical points to a different URL
                canonical_norm = canonical_href.rstrip("/")
                current_norm = url.rstrip("/")
                if canonical_norm and canonical_norm != current_norm:
                    result["canonical_issues"] = True

        # Language
        html_tag = soup.find("html")
        if html_tag:
            lang = html_tag.get("lang", "")
            result["language"] = lang.strip() or None

        # H1
        h1_tags = soup.find_all("h1")
        if h1_tags:
            result["h1"] = h1_tags[0].get_text(strip=True) or None
            # Multiple H1 is flagged at the audit layer, store the first one

        # H2 list
        result["h2_list"] = [
            h.get_text(strip=True) for h in soup.find_all("h2") if h.get_text(strip=True)
        ]

        # H3 list
        result["h3_list"] = [
            h.get_text(strip=True) for h in soup.find_all("h3") if h.get_text(strip=True)
        ]

        # Links
        internal_links = []
        external_links = []
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"].strip()
            if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
                continue
            full_url = urljoin(url, href)
            link_parsed = urlparse(full_url)
            if link_parsed.scheme not in ("http", "https"):
                continue
            if link_parsed.netloc == base_domain:
                internal_links.append(full_url)
            else:
                external_links.append(full_url)

        result["internal_links"] = internal_links
        result["external_links"] = external_links

        # Images missing alt
        images_missing_alt = sum(
            1
            for img in soup.find_all("img")
            if not (img.get("alt") or "").strip()
        )
        result["images_missing_alt"] = images_missing_alt

        # Structured data (JSON-LD)
        structured_data = []
        for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
            try:
                data = json.loads(script.string or "")
                structured_data.append(data)
            except (json.JSONDecodeError, TypeError):
                pass
        result["structured_data"] = structured_data

        return result
