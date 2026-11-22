"""
Unit tests for ranking calculator, visibility score, traffic estimator, SSRF guard.
Run with: python3.11 -m pytest tests/ -v
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import asyncio
from datetime import datetime, timezone


# ── Ranking Calculator Tests ──────────────────────────────────────────────────
from services.serp.base import SerpResponse, SerpOrganicResult
from services.ranking.calculator import find_domain_ranking


def make_serp(results):
    return SerpResponse(
        keyword="test", country="IN", language="en", device="desktop",
        provider="mock", total_results=1_000_000,
        organic_results=results, paid_results=[],
        cost_usd=0.0, fetched_at=datetime.now(timezone.utc),
        raw_response=None, success=True,
    )


class TestRankingCalculator:
    def test_exact_domain_match(self):
        results = [
            SerpOrganicResult(1, "https://target.com/page", "target.com", "Title", "Desc"),
            SerpOrganicResult(2, "https://other.com/", "other.com", "Other", "Desc"),
        ]
        r = find_domain_ranking(make_serp(results), "target.com")
        assert r["found"] is True
        assert r["best_position"] == 1
        assert len(r["ranking_urls"]) == 1

    def test_www_prefix_stripped(self):
        results = [SerpOrganicResult(3, "https://www.target.com/", "www.target.com", "T", "D")]
        r = find_domain_ranking(make_serp(results), "target.com")
        assert r["found"] is True
        assert r["best_position"] == 3

    def test_subdomain_match(self):
        results = [SerpOrganicResult(5, "https://pro.target.com/", "pro.target.com", "T", "D")]
        r = find_domain_ranking(make_serp(results), "target.com", check_subdomains=True)
        assert r["found"] is True
        assert r["best_position"] == 5

    def test_subdomain_not_matched_when_disabled(self):
        results = [SerpOrganicResult(5, "https://pro.target.com/", "pro.target.com", "T", "D")]
        r = find_domain_ranking(make_serp(results), "target.com", check_subdomains=False)
        assert r["found"] is False

    def test_domain_not_found(self):
        results = [SerpOrganicResult(1, "https://other.com/", "other.com", "O", "D")]
        r = find_domain_ranking(make_serp(results), "nothere.com")
        assert r["found"] is False
        assert r["best_position"] is None

    def test_multiple_ranking_urls(self):
        results = [
            SerpOrganicResult(1, "https://target.com/p1", "target.com", "P1", "D"),
            SerpOrganicResult(4, "https://target.com/p2", "target.com", "P2", "D"),
            SerpOrganicResult(8, "https://target.com/p3", "target.com", "P3", "D"),
        ]
        r = find_domain_ranking(make_serp(results), "target.com")
        assert r["found"] is True
        assert r["best_position"] == 1
        assert len(r["ranking_urls"]) == 3

    def test_not_found_in_depth_noted(self):
        """Not finding in 20 results doesn't mean globally not ranking."""
        results = [SerpOrganicResult(i+1, f"https://site{i}.com/", f"site{i}.com", "", "") for i in range(20)]
        r = find_domain_ranking(make_serp(results), "absent.com")
        assert r["found"] is False
        assert r["result_depth_checked"] == 20
        # Caller must NOT conclude "globally not ranking" from this


# ── Visibility Score Tests ────────────────────────────────────────────────────
from services.visibility_score import calculate_visibility_score, get_ctr, KeywordRankInput


class TestVisibilityScore:
    def test_ctr_decreases_with_position(self):
        assert get_ctr(1) > get_ctr(2) > get_ctr(5) > get_ctr(10)

    def test_ctr_zero_for_none(self):
        assert get_ctr(None) == 0.0

    def test_ctr_low_beyond_top20(self):
        assert get_ctr(50) < 0.01

    def test_mobile_ctr_lower_than_desktop(self):
        assert get_ctr(1, "mobile") < get_ctr(1, "desktop")

    def test_empty_keywords_returns_zero(self):
        result = calculate_visibility_score([])
        assert result.score == 0.0

    def test_all_ranked_top1(self):
        kws = [KeywordRankInput("kw1", 1, 1000), KeywordRankInput("kw2", 1, 1000)]
        result = calculate_visibility_score(kws)
        assert result.score > 20  # position 1 = 31.6% CTR → score ~31.6

    def test_none_ranked_zero_score(self):
        kws = [KeywordRankInput("kw1", None, 1000), KeywordRankInput("kw2", None, 500)]
        result = calculate_visibility_score(kws)
        assert result.score == 0.0

    def test_always_marked_as_estimate(self):
        kws = [KeywordRankInput("kw", 5, 1000)]
        result = calculate_visibility_score(kws)
        assert "estimate" in result.disclaimer.lower()
        assert "not" in result.disclaimer.lower()

    def test_top3_top10_counts(self):
        kws = [
            KeywordRankInput("a", 1, 100),
            KeywordRankInput("b", 3, 100),
            KeywordRankInput("c", 7, 100),
            KeywordRankInput("d", 15, 100),
            KeywordRankInput("e", None, 100),
        ]
        r = calculate_visibility_score(kws)
        assert r.keywords_in_top3 == 2
        assert r.keywords_in_top10 == 3
        assert r.keywords_in_top20 == 4
        assert r.keywords_not_found == 1


# ── Traffic Estimator Tests ───────────────────────────────────────────────────
from services.traffic.estimator import estimate_monthly_traffic, estimate_ctr


class TestTrafficEstimator:
    def test_always_marked_estimate(self):
        result = estimate_monthly_traffic(10000, 1)
        assert result["is_estimate"] is True
        assert "disclaimer" in result

    def test_position1_highest_traffic(self):
        r1 = estimate_monthly_traffic(10000, 1)
        r5 = estimate_monthly_traffic(10000, 5)
        assert r1["estimated_monthly_clicks"] > r5["estimated_monthly_clicks"]

    def test_no_traffic_for_none_position(self):
        result = estimate_monthly_traffic(10000, None)
        assert result["estimated_monthly_clicks"] == 0

    def test_reasonable_position1_estimate(self):
        result = estimate_monthly_traffic(10000, 1)
        # ~31.6% CTR → ~3160 clicks
        assert 2500 <= result["estimated_monthly_clicks"] <= 4000


# ── SSRF Protection Tests ─────────────────────────────────────────────────────
from services.crawler.validator import validate_url_for_crawl


class TestSSRFProtection:
    def test_blocks_private_192_168(self):
        safe, _ = validate_url_for_crawl("http://192.168.1.1/")
        assert not safe

    def test_blocks_10_network(self):
        safe, _ = validate_url_for_crawl("http://10.0.0.1/admin")
        assert not safe

    def test_blocks_localhost_name(self):
        safe, _ = validate_url_for_crawl("http://localhost/")
        assert not safe

    def test_blocks_127_loopback(self):
        safe, _ = validate_url_for_crawl("http://127.0.0.1/")
        assert not safe

    def test_blocks_ftp_scheme(self):
        safe, _ = validate_url_for_crawl("ftp://files.example.com/")
        assert not safe

    def test_blocks_file_scheme(self):
        safe, _ = validate_url_for_crawl("file:///etc/passwd")
        assert not safe

    def test_blocks_empty_url(self):
        safe, _ = validate_url_for_crawl("")
        assert not safe


# ── Mock SERP Provider Tests ──────────────────────────────────────────────────
from services.serp.mock_provider import MockSerpProvider


class TestMockSerpProvider:
    def test_returns_results(self):
        provider = MockSerpProvider()
        result = asyncio.run(provider.search("test keyword", "IN", "en"))
        assert result.success is True
        assert len(result.organic_results) > 0
        assert result.provider == "mock"
        assert result.cost_usd == 0.0

    def test_provider_name(self):
        assert MockSerpProvider().get_provider_name() == "mock"

    def test_zero_cost(self):
        assert MockSerpProvider().estimate_cost(100) == 0.0

    def test_custom_results(self):
        custom = [SerpOrganicResult(1, "https://custom.com/", "custom.com", "Custom", "Desc")]
        provider = MockSerpProvider(mock_results=custom)
        result = asyncio.run(provider.search("kw", "US", "en"))
        assert result.organic_results[0].domain == "custom.com"
