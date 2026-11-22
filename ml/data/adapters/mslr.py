"""
Adapter: Microsoft MSLR-WEB10K / MSLR-WEB30K
==============================================
Loads the Microsoft Learning-to-Rank datasets for training LTR models.

Dataset facts:
  Source   : https://www.microsoft.com/en-us/research/project/mslr/
  Mirror   : Available via TensorFlow Datasets (tfds.ranking.mslr_web)
             and academic mirrors (OpenDataLab, Kaggle)
  License  : Microsoft Research Data License Agreement
             Academic/non-commercial research use only.
             Requires downloading from Microsoft directly.
  Format   : SVMlight — one query-document pair per line
  Rows     : WEB10K = ~1.2M pairs, WEB30K = ~3.8M pairs
  Features : 136 numeric features per pair
  Labels   : 0=Irrelevant, 1=Somewhat, 2=Relevant, 3=Highly, 4=Perfect
  Labels from: Microsoft Bing relevance judges (NOT Google ranking labels)

IMPORTANT LEGAL/ETHICAL NOTES:
  1. You MUST download MSLR from Microsoft Research directly:
     https://www.microsoft.com/en-us/research/project/mslr/
     and agree to their license terms before use.
  2. This adapter does NOT auto-download — it only reads from a local path.
  3. Bing relevance labels ≠ Google ranking positions. Never treat them
     as equivalent.
  4. The 136 features represent Bing-era ranking signals; they may not
     directly map to current Google ranking factors.

MSLR Feature Groups (all 136 features):
  1–42  : Query-document term match features
          (TF, IDF, BM25 on body/title/URL/anchor text)
  43–72 : Page quality features
          (PageRank, HITS authority/hub, inbound link counts)
  73–96 : Query features
          (query length, query frequency)
  97–136: URL-based features
          (URL depth, URL length, number of slashes)
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
import pandas as pd

from ml.data.ingestion import DatasetIngestion, DatasetRecord

logger = logging.getLogger(__name__)

DATASET_ID = "mslr-web10k"
SOURCE_URL = "https://www.microsoft.com/en-us/research/project/mslr/"
LICENSE    = "Microsoft Research Data License — Non-Commercial Research Only"
N_FEATURES = 136

# Human-readable feature group labels (grouped summary)
FEATURE_GROUPS = {
    "1-6":    "Covered query term number (body, anchor, title, URL, whole doc, avg)",
    "7-12":   "Covered query term ratio",
    "13-18":  "Stream length (body, anchor, title, URL, whole doc, avg)",
    "19-24":  "IDF (inverse document frequency)",
    "25-30":  "Sum of TF-IDF",
    "31-36":  "Min/Max/Mean/Variance TF",
    "37-42":  "BM25 scores",
    "43-45":  "PageRank, HITS authority, HITS hub",
    "46-48":  "In-link count, out-link count",
    "49-54":  "Number of slash/domain depth/URL length",
    "55-60":  "Site CTR, query CTR features",
    "61-72":  "Quality scores, age, language match",
    "73-96":  "Query-level aggregate features",
    "97-136": "Additional relevance and freshness features",
}


def load_fold(
    data_dir: str,
    fold: int = 1,
    split: str = "train",
    max_rows: Optional[int] = None,
    record_provenance: bool = True,
) -> Tuple[pd.DataFrame, DatasetRecord]:
    """
    Load one MSLR fold from local disk.

    Args:
        data_dir  : Path to the MSLR directory, e.g. "/data/MSLR-WEB10K"
                    Must contain Fold1/, Fold2/, ..., Fold5/ subdirectories.
        fold      : Which fold to load (1–5). Default: 1.
        split     : "train", "vali", or "test". Default: "train".
        max_rows  : Limit rows for testing
        record_provenance: Save DatasetRecord to catalog.json

    Returns:
        (df, DatasetRecord)
        df columns: label, qid, f1 ... f136
    """
    fold_dir  = Path(data_dir) / f"Fold{fold}"
    file_path = fold_dir / f"{split}.txt"

    if not file_path.exists():
        raise FileNotFoundError(
            f"MSLR file not found: {file_path}\n"
            f"Download from: {SOURCE_URL}\n"
            f"You must accept Microsoft's data license before use."
        )

    logger.info(f"Loading MSLR fold {fold}/{split} from {file_path}")
    df = DatasetIngestion.load_svmlight(str(file_path), n_features=N_FEATURES)

    n_original = len(df)
    if max_rows:
        df = df.head(max_rows)

    df = DatasetIngestion.tag_real(df, DATASET_ID)

    n_queries = df["qid"].nunique()
    label_dist = df["label"].value_counts().sort_index().to_dict()

    record = DatasetRecord(
        dataset_id=f"{DATASET_ID}-fold{fold}-{split}",
        display_name=f"MSLR-WEB10K Fold {fold} ({split})",
        source_url=SOURCE_URL,
        license=LICENSE,
        is_synthetic=False,
        download_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        version=f"fold{fold}-{split}",
        n_rows_original=n_original,
        n_rows_after_clean=len(df),
        columns_original=[f"f{i}" for i in range(1, N_FEATURES + 1)],
        columns_mapped=df.columns.tolist(),
        target_model="LearningToRankModel (future Phase 5)",
        preprocessing_steps=[
            f"Loaded SVMlight file: {file_path}",
            f"Rows: {n_original:,}, Queries: {n_queries:,}",
        ],
        statistics={
            "n_queries": n_queries,
            "label_distribution": {str(k): v for k, v in label_dist.items()},
            "mean_docs_per_query": round(len(df) / n_queries, 1),
        },
        limitations=(
            "Labels are Bing relevance judgements, NOT Google ranking positions. "
            "136 features are Bing-era signals, not confirmed Google factors. "
            "For academic Learning-to-Rank research only. "
            "Requires explicit Microsoft license agreement before use."
        ),
        notes=f"Fold {fold}, split={split}. License agreement required.",
    )

    if record_provenance:
        record.save_to_catalog()

    return df, record


def feature_names() -> list:
    """Return list of all 136 MSLR feature column names."""
    return [f"f{i}" for i in range(1, N_FEATURES + 1)]


def build_ltr_arrays(df: pd.DataFrame) -> tuple:
    """
    Convert MSLR DataFrame to numpy arrays for LTR training.

    Returns:
        (X, y, qids)
        X: float32 array shape (n_samples, 136)
        y: int array of relevance labels (0–4)
        qids: int array of query IDs (for group-aware ranking metrics)
    """
    feat_cols = feature_names()
    X    = df[feat_cols].values.astype(np.float32)
    y    = df["label"].values.astype(np.int32)
    qids = df["qid"].values.astype(np.int32)
    return X, y, qids
