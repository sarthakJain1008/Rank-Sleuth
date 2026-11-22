"""
Traffic estimator — CTR model and monthly traffic estimation.

IMPORTANT: All results are ESTIMATES based on industry-average CTR curves.
They are NOT actual traffic data and should never be presented as such.
"""

# Industry-standard CTR curve (desktop organic, no SERP features)
# Source: aggregated industry studies; actual CTR varies by query, SERP layout, brand, etc.
CTR_CURVE = {
    1: 0.316,
    2: 0.158,
    3: 0.096,
    4: 0.072,
    5: 0.057,
    6: 0.045,
    7: 0.038,
    8: 0.030,
    9: 0.027,
    10: 0.023,
}


def estimate_ctr(position: int, device: str = "desktop") -> float:
    """
    Returns estimated CTR for a given SERP position.

    Args:
        position: SERP position (1-based). None or <1 returns 0.0.
        device: 'desktop' or 'mobile'. Mobile gets an 0.85x multiplier.

    Returns:
        Estimated CTR as a float between 0.0 and 1.0.
    """
    if position is None or position < 1:
        return 0.0

    mobile_factor = 0.85 if device == "mobile" else 1.0

    if position <= 10:
        base = CTR_CURVE.get(position, 0.023)
    elif position <= 20:
        base = 0.01
    elif position <= 50:
        base = 0.005
    else:
        base = 0.001

    return round(base * mobile_factor, 4)


def estimate_monthly_traffic(
    search_volume: int,
    position: int,
    device: str = "desktop",
) -> dict:
    """
    Returns estimated monthly organic traffic for a keyword at a given position.

    ALWAYS clearly marks result as an estimate — never present as real traffic data.

    Args:
        search_volume: Monthly search volume for the keyword.
        position: SERP position (1-based).
        device: 'desktop' or 'mobile'.

    Returns:
        dict with estimated traffic, CTR, and mandatory disclaimer.
    """
    ctr = estimate_ctr(position, device)
    clicks = int(search_volume * ctr)

    return {
        "search_volume": search_volume,
        "position": position,
        "device": device,
        "estimated_ctr": ctr,
        "estimated_monthly_clicks": clicks,
        "is_estimate": True,  # ALWAYS TRUE — this is never real traffic data
        "ctr_model": "v1_standard",
        "disclaimer": (
            "Estimated clicks based on position CTR model. "
            "Not actual traffic data. Actual traffic varies by brand, "
            "query intent, SERP features, and seasonality."
        ),
    }
