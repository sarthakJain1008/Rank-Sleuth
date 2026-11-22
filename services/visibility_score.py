"""
SEO Visibility Score calculator.

Formula:
  Visibility Score = 100 × Σ(search_volume_i × CTR(position_i)) / Σ(search_volume_i)

The score is:
- Our own calculated metric (not an official Google metric)
- Stored with calculation version, date, keyword set, location, device
- Clearly separated from actual Google Search Console data
- Clearly separated from third-party traffic estimates

CTR model v1 is based on industry average organic CTR curves.
Mobile CTR values are reduced by 15% from desktop estimates.
"""
from typing import List, Optional
from dataclasses import dataclass
from datetime import datetime, timezone


# ── CTR Curve (desktop organic, v1) ──────────────────────────────────────────
# Source: Industry aggregate studies. Treated as ESTIMATES, not measured CTR.
_CTR_DESKTOP = {
    1: 0.316, 2: 0.158, 3: 0.096, 4: 0.072, 5: 0.057,
    6: 0.045, 7: 0.038, 8: 0.030, 9: 0.027, 10: 0.023,
}
_CTR_POSITIONS_11_20 = 0.010
_CTR_POSITIONS_21_50 = 0.005
_CTR_POSITIONS_51_PLUS = 0.001
_MOBILE_FACTOR = 0.85
CTR_MODEL_VERSION = "v1"


def get_ctr(position: Optional[int], device: str = "desktop") -> float:
    """
    Returns the estimated CTR for a given position.
    Returns 0.0 for None (keyword not ranked / not found in result depth).
    """
    if position is None or position < 1:
        return 0.0
    factor = _MOBILE_FACTOR if device == "mobile" else 1.0
    if position <= 10:
        base = _CTR_DESKTOP.get(position, 0.023)
    elif position <= 20:
        base = _CTR_POSITIONS_11_20
    elif position <= 50:
        base = _CTR_POSITIONS_21_50
    else:
        base = _CTR_POSITIONS_51_PLUS
    return round(base * factor, 5)


@dataclass
class KeywordRankInput:
    keyword: str
    position: Optional[int]        # None = not found in result depth
    search_volume: Optional[int]   # monthly searches; None = unknown
    device: str = "desktop"


@dataclass
class VisibilityScoreResult:
    score: float                   # 0.0 – 100.0
    total_keywords: int
    keywords_with_volume: int
    keywords_ranked: int
    keywords_in_top3: int
    keywords_in_top10: int
    keywords_in_top20: int
    keywords_not_found: int
    weighted_sum: float
    volume_sum: float
    calculation_version: str
    calculated_at: datetime
    device: str
    country: str
    disclaimer: str = (
        "This SEO Visibility Score is a calculated estimate using "
        "observed SERP positions and an industry-average CTR model. "
        "It is NOT an official Google metric and does not represent "
        "actual traffic, clicks, or impressions."
    )


def calculate_visibility_score(
    keywords: List[KeywordRankInput],
    country: str = "US",
    device: str = "desktop",
) -> VisibilityScoreResult:
    """
    Calculates the SEO Visibility Score for a domain across a keyword set.

    Keywords without search volume use a weight of 1 (unweighted contribution).
    Keywords not found in the checked result depth contribute 0 to the score.
    """
    if not keywords:
        return VisibilityScoreResult(
            score=0.0, total_keywords=0, keywords_with_volume=0,
            keywords_ranked=0, keywords_in_top3=0, keywords_in_top10=0,
            keywords_in_top20=0, keywords_not_found=0,
            weighted_sum=0.0, volume_sum=0.0,
            calculation_version=CTR_MODEL_VERSION,
            calculated_at=datetime.now(timezone.utc),
            device=device, country=country,
        )

    weighted_sum = 0.0
    volume_sum = 0.0
    ranked = 0
    top3 = top10 = top20 = not_found = 0
    keywords_with_volume = 0

    for kw in keywords:
        weight = kw.search_volume if (kw.search_volume and kw.search_volume > 0) else 1
        if kw.search_volume and kw.search_volume > 0:
            keywords_with_volume += 1

        ctr = get_ctr(kw.position, device)
        weighted_sum += weight * ctr
        volume_sum += weight

        if kw.position is not None:
            ranked += 1
            if kw.position <= 3:
                top3 += 1
            if kw.position <= 10:
                top10 += 1
            if kw.position <= 20:
                top20 += 1
        else:
            not_found += 1

    score = 100.0 * (weighted_sum / volume_sum) if volume_sum > 0 else 0.0
    score = round(min(100.0, max(0.0, score)), 2)

    return VisibilityScoreResult(
        score=score,
        total_keywords=len(keywords),
        keywords_with_volume=keywords_with_volume,
        keywords_ranked=ranked,
        keywords_in_top3=top3,
        keywords_in_top10=top10,
        keywords_in_top20=top20,
        keywords_not_found=not_found,
        weighted_sum=round(weighted_sum, 6),
        volume_sum=round(volume_sum, 2),
        calculation_version=CTR_MODEL_VERSION,
        calculated_at=datetime.now(timezone.utc),
        device=device,
        country=country,
    )
