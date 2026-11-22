"""
Adapter: searchstudies/SEO-Data-Dive-Data-Challenge-2025
=========================================================
Maps the real SEO-Data-Dive dataset to our internal ML schemas.

Dataset facts (confirmed by direct inspection):
  Source  : https://huggingface.co/datasets/searchstudies/SEO-Data-Dive-Data-Challenge-2025
  License : CC BY 4.0 (stated in dataset README)
  Rows    : 87,201
  Splits  : train only
  Engine  : Bing (searchengine field shows Bing_DE, Bing_EN, etc.)
  Positions: 1–20 (SERP page 1 and 2)

IMPORTANT CONSTRAINTS:
  - Rankings are from BING, not Google. Treat as general web search signal,
    NOT as proof of Google ranking behaviour.
  - seo_score is computed by a third-party tool (the dataset authors), NOT
    by Google. Never present as official Google quality score.
  - loading_time has corrupt negative values (artifact of timing measurement);
    these must be clipped to [0, 300] before use.

Provides:
  load_for_opportunity_predictor() → pd.DataFrame matching our 11-feature schema
  load_for_keyword_clustering()    → pd.DataFrame with real query strings
  load_raw()                       → unmodified source DataFrame
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

import numpy as np
import pandas as pd

from ml.data.ingestion import DatasetIngestion, DatasetRecord

logger = logging.getLogger(__name__)

HF_PATH    = "searchstudies/SEO-Data-Dive-Data-Challenge-2025"
DATASET_ID = "seo-data-dive-2025"
LICENSE    = "CC BY 4.0"
SOURCE_URL = "https://huggingface.co/datasets/searchstudies/SEO-Data-Dive-Data-Challenge-2025"

# Columns we actually use from the 52-column source
REQUIRED_COLS = [
    "position", "query", "url", "seo_score",
    "loading_time", "content_length_score", "keyword_optimization_score",
    "title_score", "description_score", "heading_structure_score",
    "image_optimization_score", "internal_link_count", "external_link_count",
    "https", "canonical", "sitemap", "robots_txt", "seo_classification",
]

# Mapping to our internal OpportunityPredictor feature schema
# Our schema: current_position, search_volume, keyword_difficulty, ctr,
#             impressions, clicks, position_trend, content_length,
#             backlinks, page_speed_score, keyword_length
COLUMN_MAP = {
    "position":                   "current_position",
    "loading_time":               "_loading_time_raw",    # needs clipping
    "content_length_score":       "content_length",        # 0-100 score proxy
    "keyword_optimization_score": "keyword_difficulty",    # inverted: 100-score
    "title_score":                "_title_score",
    "description_score":          "_desc_score",
    "heading_structure_score":    "_heading_score",
    "image_optimization_score":   "image_optimization_score",
    "internal_link_count":        "backlinks",             # best available proxy
    "external_link_count":        "_ext_links",
    "https":                      "_https",
    "canonical":                  "_canonical",
    "seo_classification":         "_seo_class_raw",
}

SEO_CLASS_MAP = {
    "most_probably_optimized":     1,
    "probably_optimized":          1,
    "probably_not_optimized":      0,
    "most_probably_not_optimized": 0,
}


def load_raw(max_rows: Optional[int] = None) -> pd.DataFrame:
    """Return raw unmodified SEO-Data-Dive DataFrame (provenance-tagged)."""
    df = DatasetIngestion.load_hf_dataset(HF_PATH, split="train", max_rows=max_rows)
    return DatasetIngestion.tag_real(df, DATASET_ID)


def load_for_opportunity_predictor(
    max_rows: Optional[int] = None,
    clip_loading_time: bool = True,
    record_provenance: bool = True,
) -> tuple[pd.DataFrame, DatasetRecord]:
    """
    Load SEO-Data-Dive and map it to the OpportunityPredictor feature schema.

    Opportunity label definition (documented heuristic, not from Google):
      is_opportunity = 1 if:
        - position is 4–20  (top-2 pages but not #1–3)
        - seo_classification is 'probably_optimized' or 'most_probably_optimized'
          (page has good on-page SEO → content improvement could lift it to top 3)

    Features derived:
      current_position    ← position (1–20, integer)
      search_volume       ← NOT available in this dataset → filled with NaN, excluded
      keyword_difficulty  ← 100 - keyword_optimization_score  (inverted: harder = less optimised)
      ctr                 ← estimated from CTR curve by position (not measured)
      impressions         ← NOT available → excluded
      clicks              ← NOT available → excluded
      position_trend      ← NOT available → excluded
      content_length      ← content_length_score (0–100)
      backlinks           ← internal_link_count (closest proxy available)
      page_speed_score    ← 100 - clipped(loading_time) mapped to 0–100
      keyword_length      ← len(query.split())

    Returns:
        (feature_df, DatasetRecord)  — feature_df has _data_source column
    """
    preprocessing_steps = []

    # --- Load ---
    df_raw = DatasetIngestion.load_hf_dataset(HF_PATH, split="train", max_rows=max_rows)
    n_original = len(df_raw)
    preprocessing_steps.append(f"Loaded {n_original:,} rows from {HF_PATH}")

    # --- Select relevant columns ---
    available = [c for c in REQUIRED_COLS if c in df_raw.columns]
    df = df_raw[available].copy()

    # --- seo_score: stored as str, coerce to float ---
    df["seo_score"] = pd.to_numeric(df["seo_score"], errors="coerce")
    preprocessing_steps.append("seo_score coerced str→float")

    # --- Drop rows with null position or query ---
    before = len(df)
    df = df.dropna(subset=["position", "query"])
    preprocessing_steps.append(f"Dropped {before-len(df)} rows with null position/query")

    # --- Clip loading_time (has corrupt large negative values) ---
    if clip_loading_time and "loading_time" in df.columns:
        df = DatasetIngestion.clip_outliers(df, "loading_time", low_pct=0.5, high_pct=99.5)
        df["loading_time"] = df["loading_time"].clip(lower=0)
        preprocessing_steps.append("loading_time clipped [0, p99.5]; negatives zeroed")

    # --- Remove duplicates on (query, url) ---
    df, n_dupes = DatasetIngestion.remove_duplicates(df, subset=["query", "url"],
                                                      log_prefix=DATASET_ID)
    preprocessing_steps.append(f"Removed {n_dupes:,} duplicate (query, url) pairs")

    # --- Build feature DataFrame ---
    out = pd.DataFrame()
    out["current_position"]  = df["position"].astype(float)
    out["keyword_difficulty"] = (100 - df["keyword_optimization_score"].fillna(50)).clip(0, 100)
    out["content_length"]     = df["content_length_score"].fillna(50)
    out["backlinks"]          = df["internal_link_count"].fillna(0)
    out["page_speed_score"]   = (
        100 - (df["loading_time"].fillna(2).clip(0, 10) * 10)
    ).clip(0, 100)
    out["keyword_length"]     = df["query"].fillna("").apply(lambda q: len(str(q).split()))
    out["https_flag"]         = df["https"].fillna(False).astype(int)
    out["has_canonical"]      = df["canonical"].fillna(0).astype(int)
    out["has_sitemap"]        = df["sitemap"].fillna(0).astype(int)

    # CTR proxy by position using industry-standard Sistrix curve
    ctr_curve = {1:28.5, 2:15.7, 3:11.0, 4:8.0, 5:7.2, 6:5.1, 7:4.0,
                 8:3.2, 9:2.8, 10:2.5}
    out["ctr"] = out["current_position"].apply(
        lambda p: ctr_curve.get(int(p), max(0.5, 2.5 - (p - 10) * 0.2))
    )
    preprocessing_steps.append(
        "ctr derived from Sistrix CTR curve by position (not measured, estimate)"
    )

    # --- Opportunity label ---
    # is_opportunity=1 when page is NOT already in top-3 AND is well-optimised
    seo_class_numeric = df["seo_classification"].map(SEO_CLASS_MAP).fillna(0)
    out["is_opportunity"] = (
        (out["current_position"] >= 4) &
        (out["current_position"] <= 20) &
        (seo_class_numeric == 1)
    ).astype(int)
    preprocessing_steps.append(
        "is_opportunity: position 4–20 AND seo_classification=probably/most_probably_optimized"
    )

    # --- Tag provenance ---
    out = DatasetIngestion.tag_real(out, DATASET_ID)
    n_clean = len(out)

    # --- Statistics ---
    pos_dist = out["current_position"].value_counts().sort_index().to_dict()
    opp_rate = round(out["is_opportunity"].mean() * 100, 1)
    stats = {
        "position_distribution": {str(k): v for k, v in pos_dist.items()},
        "opportunity_rate_pct": opp_rate,
        "n_opportunity": int(out["is_opportunity"].sum()),
        "n_no_opportunity": int((1 - out["is_opportunity"]).sum()),
        "search_engines_in_source": ["Bing_DE", "Bing_EN", "other Bing variants"],
    }

    record = DatasetRecord(
        dataset_id=DATASET_ID,
        display_name="SEO Data Dive 2025",
        source_url=SOURCE_URL,
        license=LICENSE,
        is_synthetic=False,
        download_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        version="1.0",
        n_rows_original=n_original,
        n_rows_after_clean=n_clean,
        columns_original=REQUIRED_COLS,
        columns_mapped=out.columns.tolist(),
        target_model="RankingOpportunityPredictor",
        preprocessing_steps=preprocessing_steps,
        statistics=stats,
        limitations=(
            "Rankings sourced from Bing, not Google. "
            "seo_score is a third-party computed metric, not an official Google signal. "
            "search_volume, impressions, clicks, and position_trend are NOT available in this dataset — "
            "features that depend on these are excluded or estimated. "
            "loading_time had corrupt negative values in ~1.5% of rows, clipped to [0, p99.5]. "
            "CTR is estimated from Sistrix curve, not measured."
        ),
        notes="Opportunity label is a documented heuristic, not human-annotated.",
    )

    if record_provenance:
        record.save_to_catalog()

    return out, record


def load_for_keyword_clustering(max_rows: Optional[int] = None) -> pd.DataFrame:
    """
    Extract real search queries from SEO-Data-Dive for keyword clustering.

    Returns DataFrame with columns: query, _data_source
    """
    df = DatasetIngestion.load_hf_dataset(HF_PATH, split="train",
                                           columns=["query"], max_rows=max_rows)
    df = df.dropna(subset=["query"])
    df, _ = DatasetIngestion.remove_duplicates(df, subset=["query"], log_prefix=DATASET_ID)
    return DatasetIngestion.tag_real(df, DATASET_ID)
