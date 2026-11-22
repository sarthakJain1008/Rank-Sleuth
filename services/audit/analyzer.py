"""Technical SEO analyzer — evaluates crawled pages for SEO issues."""
from collections import Counter
from typing import List


ISSUE_DEFINITIONS = {
    "missing_title": {
        "severity": "critical",
        "title": "Missing Page Title",
        "description": "The page has no <title> tag or the title is empty.",
        "recommendation": "Add a unique, descriptive <title> tag (50-60 characters) to every page.",
    },
    "duplicate_title": {
        "severity": "warning",
        "title": "Duplicate Page Title",
        "description": "Multiple pages share the same title tag.",
        "recommendation": "Make each page title unique and descriptive of its content.",
    },
    "missing_meta_description": {
        "severity": "warning",
        "title": "Missing Meta Description",
        "description": "The page has no meta description.",
        "recommendation": "Add a unique meta description (150-160 characters) to improve SERP click-through rates.",
    },
    "duplicate_meta_description": {
        "severity": "warning",
        "title": "Duplicate Meta Description",
        "description": "Multiple pages share the same meta description.",
        "recommendation": "Write a unique meta description for each page.",
    },
    "missing_h1": {
        "severity": "warning",
        "title": "Missing H1 Tag",
        "description": "The page has no H1 heading.",
        "recommendation": "Add a single, descriptive H1 tag that reflects the page's main topic.",
    },
    "multiple_h1": {
        "severity": "info",
        "title": "Multiple H1 Tags",
        "description": "The page has more than one H1 heading.",
        "recommendation": "Use a single H1 tag per page to clearly indicate the main topic.",
    },
    "images_missing_alt": {
        "severity": "warning",
        "title": "Images Missing Alt Text",
        "description": "One or more images are missing alt attributes.",
        "recommendation": "Add descriptive alt text to all images for accessibility and SEO.",
    },
    "canonical_issues": {
        "severity": "warning",
        "title": "Canonical URL Issue",
        "description": "The canonical tag points to a different URL than the current page.",
        "recommendation": "Ensure the canonical URL is correct. If this page is the preferred version, the canonical should self-reference.",
    },
    "non_indexable": {
        "severity": "critical",
        "title": "Page Not Indexable",
        "description": "The page has a robots meta tag with 'noindex'.",
        "recommendation": "Review and remove 'noindex' directives from pages that should be indexed.",
    },
    "slow_page": {
        "severity": "warning",
        "title": "Slow Page Response Time",
        "description": "The page took over 3 seconds to load.",
        "recommendation": "Optimize server response time, enable caching, and reduce page weight.",
    },
    "large_page": {
        "severity": "warning",
        "title": "Large Page Size",
        "description": "The page exceeds 2 MB in size.",
        "recommendation": "Compress images, minify CSS/JS, and reduce HTML payload to improve load time.",
    },
}

# Score penalty per issue (applied per affected page)
SEVERITY_PENALTY = {
    "critical": 10,
    "warning": 5,
    "info": 2,
}


class TechnicalSEOAnalyzer:
    """Analyzes a list of crawled pages and produces an SEO issue report."""

    def analyze_pages(self, pages: List[dict]) -> dict:
        """
        Analyzes list of crawled pages (dicts with CrawledPage fields).

        Returns:
            {
                "overall_score": float,   # 0-100, NOT an official Google score
                "score_breakdown": dict,
                "issues": List[dict],
                "pages_analyzed": int,
            }

        NOTE: 'overall_score' is an internal estimate, not an official metric
        from Google or any other search engine.
        """
        if not pages:
            return {
                "overall_score": 100.0,
                "score_breakdown": {},
                "issues": [],
                "pages_analyzed": 0,
                "disclaimer": (
                    "Score is an internal SEO estimate only. "
                    "It does not represent any official Google or search engine metric."
                ),
            }

        indexable_pages = [p for p in pages if p.get("http_status") == 200]
        issues_raw: List[dict] = []
        total_penalty = 0.0

        # --- Collect title/description texts for duplicate detection ---
        titles: list[str] = []
        descs: list[str] = []
        for p in indexable_pages:
            t = (p.get("page_title") or "").strip()
            d = (p.get("meta_description") or "").strip()
            if t:
                titles.append(t)
            if d:
                descs.append(d)

        title_counts = Counter(titles)
        desc_counts = Counter(descs)

        # --- Per-page checks ---
        for page in indexable_pages:
            url = page.get("url", "unknown")
            page_title = (page.get("page_title") or "").strip()
            meta_desc = (page.get("meta_description") or "").strip()
            h1 = (page.get("h1") or "").strip()
            h2_list = page.get("h2_list") or []
            h3_list = page.get("h3_list") or []  # noqa: F841 (available for future checks)
            images_missing_alt = page.get("images_missing_alt", 0) or 0
            canonical_issues = page.get("canonical_issues", False)
            is_indexable = page.get("is_indexable", True)
            response_time_ms = page.get("response_time_ms", 0) or 0
            page_size_bytes = page.get("page_size_bytes", 0) or 0

            def add_issue(issue_type: str, affected_url: str = url):
                defn = ISSUE_DEFINITIONS[issue_type]
                issues_raw.append({
                    "issue_type": issue_type,
                    "severity": defn["severity"],
                    "affected_url": affected_url,
                    "title": defn["title"],
                    "description": defn["description"],
                    "recommendation": defn["recommendation"],
                    "count": 1,
                })

            if not page_title:
                add_issue("missing_title")
            elif title_counts.get(page_title, 0) > 1:
                add_issue("duplicate_title")

            if not meta_desc:
                add_issue("missing_meta_description")
            elif desc_counts.get(meta_desc, 0) > 1:
                add_issue("duplicate_meta_description")

            if not h1:
                add_issue("missing_h1")

            # Multiple H1: h2_list doesn't apply — check original HTML h1 count is not stored;
            # the parser stores only the first h1. We detect via a flag if available.
            # (Future: parser can store h1_count)
            h1_count = page.get("h1_count", 1)
            if h1_count and h1_count > 1:
                add_issue("multiple_h1")

            if images_missing_alt > 0:
                issues_raw.append({
                    "issue_type": "images_missing_alt",
                    "severity": "warning",
                    "affected_url": url,
                    "title": ISSUE_DEFINITIONS["images_missing_alt"]["title"],
                    "description": f"{images_missing_alt} image(s) missing alt text.",
                    "recommendation": ISSUE_DEFINITIONS["images_missing_alt"]["recommendation"],
                    "count": images_missing_alt,
                })

            if canonical_issues:
                add_issue("canonical_issues")

            if not is_indexable:
                add_issue("non_indexable")

            if response_time_ms > 3000:
                issues_raw.append({
                    "issue_type": "slow_page",
                    "severity": "warning",
                    "affected_url": url,
                    "title": ISSUE_DEFINITIONS["slow_page"]["title"],
                    "description": f"Page responded in {response_time_ms:.0f}ms (threshold: 3000ms).",
                    "recommendation": ISSUE_DEFINITIONS["slow_page"]["recommendation"],
                    "count": 1,
                })

            if page_size_bytes > 2_000_000:
                issues_raw.append({
                    "issue_type": "large_page",
                    "severity": "warning",
                    "affected_url": url,
                    "title": ISSUE_DEFINITIONS["large_page"]["title"],
                    "description": f"Page size is {page_size_bytes / 1_000_000:.1f} MB (threshold: 2 MB).",
                    "recommendation": ISSUE_DEFINITIONS["large_page"]["recommendation"],
                    "count": 1,
                })

        # --- Score calculation ---
        # Start at 100; deduct penalty per issue weighted by severity
        max_possible_penalty = len(indexable_pages) * sum(SEVERITY_PENALTY.values()) * 2
        actual_penalty = sum(
            SEVERITY_PENALTY.get(i["severity"], 0) * i.get("count", 1)
            for i in issues_raw
        )
        if max_possible_penalty > 0:
            score = max(0.0, 100.0 - (actual_penalty / max_possible_penalty) * 100.0)
        else:
            score = 100.0

        # Score breakdown by category
        breakdown: dict[str, dict] = {}
        for issue in issues_raw:
            itype = issue["issue_type"]
            if itype not in breakdown:
                breakdown[itype] = {"count": 0, "severity": issue["severity"]}
            breakdown[itype]["count"] += 1

        return {
            "overall_score": round(score, 1),
            "score_breakdown": breakdown,
            "issues": issues_raw,
            "pages_analyzed": len(pages),
            "indexable_pages_analyzed": len(indexable_pages),
            "disclaimer": (
                "Overall score is an internal SEO health estimate only. "
                "It does not represent any official Google or search engine metric."
            ),
        }
