"""
Synthetic SEO Training Dataset Generator
=========================================
Generates labelled training data for all three ML models:

  1. IntentClassifier        → (keyword, intent_label) pairs
  2. KeywordClusterer        → (keyword) list — unsupervised, no labels needed
  3. OpportunityPredictor    → (feature_vector, opportunity_label) pairs

Data quality notes:
  - All data is synthetic but statistically representative of real GSC exports.
  - Intent labels are assigned by the rule-based classifier (Stage 1) which
    has high precision on signal-rich keywords.
  - Opportunity labels are derived from a heuristic formula that mirrors
    real-world ranking signal patterns.
  - When real GSC data is available, run generate_from_gsc() instead.
"""

from __future__ import annotations

import random
import numpy as np
import pandas as pd
from typing import List, Tuple

random.seed(42)
np.random.seed(42)


# ---------------------------------------------------------------------------
# Keyword pools per intent type
# ---------------------------------------------------------------------------

INFORMATIONAL_KEYWORDS = [
    "how to do seo", "what is keyword density", "how search engines work",
    "what is a backlink", "how to improve page speed", "what is domain authority",
    "how to write meta description", "what is structured data", "how to fix 404 errors",
    "what is core web vitals", "how to do keyword research", "what is ctr in seo",
    "how to get backlinks", "what is google search console", "how to audit a website",
    "what is technical seo", "how to optimize images for seo", "what is a sitemap",
    "how to build internal links", "what is anchor text in seo",
    "how does google rank pages", "what is a canonical url",
    "how to improve bounce rate", "what is google analytics 4",
    "how to create a robots txt", "what is e-e-a-t seo",
    "how to measure seo success", "what are long tail keywords",
    "why is seo important", "how to do local seo",
    "guide to on page seo", "tutorial for google search console",
    "tips to improve ranking", "benefits of seo for small business",
    "difference between seo and sem", "learn seo basics",
    "explain google algorithm updates", "what are featured snippets",
    "how to rank on google first page", "what is search intent in seo",
]

NAVIGATIONAL_KEYWORDS = [
    "google search console login", "ahrefs official site", "semrush sign in",
    "moz dashboard", "google analytics account", "hubspot login",
    "yoast seo plugin download", "screaming frog website", "majestic seo login",
    "serpstat official portal", "ubersuggest login", "kwfinder account",
    "seobility app", "mangools login", "rankmath dashboard",
    "google keyword planner sign in", "bing webmaster tools login",
    "cloudflare dashboard", "wordpress admin login", "shopify store login",
    "google my business login", "google tag manager account",
]

COMMERCIAL_KEYWORDS = [
    "best seo tools 2024", "top keyword research tools", "semrush vs ahrefs",
    "best backlink checker", "top seo agencies", "best rank tracker software",
    "ahrefs vs moz comparison", "best free seo tools", "top technical seo tools",
    "best seo plugins for wordpress", "semrush review 2024", "ubersuggest review",
    "best keyword difficulty tools", "top 10 seo software", "ranked seo platforms",
    "best site audit tools", "top competitor analysis tools",
    "recommended rank tracking software", "best google search console alternative",
    "ahrefs vs semrush worth it", "best seo tools for small business",
    "top link building tools 2024", "best seo reporting software",
    "comparison of seo tools", "pros and cons of semrush",
]

TRANSACTIONAL_KEYWORDS = [
    "buy seo software", "seo audit service price", "hire seo expert",
    "seo consultant cost", "affordable seo services", "cheap seo tools",
    "seo agency near me", "book seo consultation", "get seo quote",
    "semrush subscription plan", "ahrefs pricing 2024", "moz pro cost",
    "seo freelancer hire", "order seo audit", "purchase keyword research tool",
    "seo services india price", "local seo service near me",
    "white label seo service buy", "get free seo trial", "subscribe to seo tool",
    "seo link building service cost", "technical seo audit price",
    "content optimization service", "seo monthly plan",
]

SEO_KEYWORDS_FOR_CLUSTERING = (
    INFORMATIONAL_KEYWORDS
    + NAVIGATIONAL_KEYWORDS
    + COMMERCIAL_KEYWORDS
    + TRANSACTIONAL_KEYWORDS
    + [
        "keyword research tool", "rank tracker", "site audit software",
        "backlink analysis", "competitor spy tool", "serp checker",
        "domain rating checker", "page authority tool", "content gap analysis",
        "keyword gap analysis", "organic traffic estimator", "ctr optimizer",
        "meta tag generator", "schema markup generator", "xml sitemap generator",
        "robots txt generator", "redirect checker", "broken link finder",
        "duplicate content checker", "page speed test", "mobile friendly test",
        "core web vitals test", "structured data tester", "rich snippet preview",
        "google serp simulator", "google trends keyword", "volume data api",
        "link building outreach", "guest post service", "press release seo",
        "local citation builder", "google business profile seo", "review management seo",
        "e commerce seo guide", "shopify seo tips", "wordpress seo guide",
        "woocommerce seo plugin", "image seo alt text", "video seo youtube",
        "voice search seo", "featured snippet optimization", "people also ask seo",
        "passage ranking google", "bert algorithm seo", "rankbrain optimization",
    ]
)


# ---------------------------------------------------------------------------
# Intent dataset
# ---------------------------------------------------------------------------

INTENT_TO_ID = {
    "Informational": 0,
    "Navigational":  1,
    "Commercial":    2,
    "Transactional": 3,
}


def generate_intent_dataset(augment_factor: int = 4) -> Tuple[List[str], List[int]]:
    """
    Generate labelled (keyword, intent_id) pairs.

    Args:
        augment_factor: multiply base keywords by shuffling/rephrasing

    Returns:
        (keywords, labels) — both lists of same length
    """
    base = {
        "Informational": INFORMATIONAL_KEYWORDS,
        "Navigational":  NAVIGATIONAL_KEYWORDS,
        "Commercial":    COMMERCIAL_KEYWORDS,
        "Transactional": TRANSACTIONAL_KEYWORDS,
    }

    keywords, labels = [], []
    for intent, kw_list in base.items():
        for kw in kw_list:
            keywords.append(kw)
            labels.append(INTENT_TO_ID[intent])
            # Simple augmentation: add plural/singular variants
            for _ in range(augment_factor - 1):
                augmented = _augment_keyword(kw, intent)
                keywords.append(augmented)
                labels.append(INTENT_TO_ID[intent])

    # Shuffle
    combined = list(zip(keywords, labels))
    random.shuffle(combined)
    keywords, labels = zip(*combined)
    return list(keywords), list(labels)


def _augment_keyword(kw: str, intent: str) -> str:
    """Simple keyword augmentation via word-level substitution."""
    synonyms = {
        "best": ["top", "recommended", "leading", "highest rated"],
        "how to": ["guide to", "steps to", "ways to", "tips for"],
        "what is": ["what are", "explain", "define", "meaning of"],
        "buy": ["purchase", "order", "get", "shop for"],
        "price": ["cost", "pricing", "rate", "fee"],
        "tools": ["software", "platform", "apps", "solutions"],
        "2024": ["2025", "2026", "this year"],
        "seo": ["search engine optimization", "seo optimization"],
    }
    result = kw
    for word, replacements in synonyms.items():
        if word in result.lower():
            result = result.lower().replace(word, random.choice(replacements), 1)
    return result


# ---------------------------------------------------------------------------
# Opportunity predictor dataset
# ---------------------------------------------------------------------------

def generate_opportunity_dataset(n_samples: int = 2000) -> pd.DataFrame:
    """
    Generate synthetic feature vectors for the ranking opportunity predictor.

    Feature engineering rules (mimics real SEO patterns):
      - High opportunity: position 4–20, high volume, low difficulty, improving trend
      - Low opportunity: position 1–3 (already ranking), or position 60–100 (too far)
    """
    rng = np.random.default_rng(42)

    # Generate raw features
    position = rng.uniform(1, 100, n_samples)
    search_volume = rng.lognormal(mean=7, sigma=2, size=n_samples).clip(10, 1_000_000).astype(int)
    keyword_difficulty = rng.uniform(0, 100, n_samples)
    impressions = (search_volume * rng.uniform(0.01, 0.5, n_samples)).astype(int)
    ctr = np.where(position <= 3, rng.uniform(15, 35, n_samples),
           np.where(position <= 10, rng.uniform(2, 15, n_samples),
                    rng.uniform(0.1, 2, n_samples)))
    clicks = (impressions * ctr / 100).astype(int)
    position_trend = rng.normal(0, 5, n_samples)   # negative = improving
    content_length = rng.integers(100, 5000, n_samples)  # numpy Generator uses .integers not .randint
    backlinks = rng.lognormal(mean=3, sigma=2, size=n_samples).clip(0, 10000).astype(int)
    page_speed_score = rng.uniform(20, 100, n_samples)
    keyword_length = rng.integers(1, 8, n_samples)  # numpy Generator uses .integers not .randint

    # Opportunity label heuristic:
    # True when: position 4-25, volume > 500, difficulty < 60, trend improving or stable
    opportunity = (
        (position >= 4) & (position <= 25) &
        (search_volume >= 500) &
        (keyword_difficulty < 65) &
        (position_trend <= 2)   # not worsening
    ).astype(int)

    df = pd.DataFrame({
        "current_position": position.round(1),
        "search_volume": search_volume,
        "keyword_difficulty": keyword_difficulty.round(1),
        "ctr": ctr.round(2),
        "impressions": impressions,
        "clicks": clicks,
        "position_trend": position_trend.round(2),
        "content_length": content_length,
        "backlinks": backlinks,
        "page_speed_score": page_speed_score.round(1),
        "keyword_length": keyword_length,
        "is_opportunity": opportunity,
    })

    return df
