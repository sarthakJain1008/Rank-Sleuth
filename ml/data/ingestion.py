"""
Dataset Ingestion Pipeline
===========================
Reusable, provenance-aware dataset ingestion for all RankSleuth ML models.

Design principles:
  - Every dataset is catalogued with source, license, download date, version.
  - Original data is NEVER silently modified; all transformations are logged.
  - Synthetic and real records are ALWAYS kept in separate DataFrames.
  - No real-world accuracy claims can be made using synthetic test data.
  - Every preprocessing step is recorded in the DatasetRecord.

Usage:
    from ml.data.ingestion import DatasetIngestion, DatasetRecord
    record = DatasetIngestion.load_hf_dataset("goker/comp-serp-data-v2")
"""

from __future__ import annotations

import json
import hashlib
import logging
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

CATALOG_PATH = Path(__file__).parent / "catalog.json"
CACHE_DIR    = Path(__file__).parent / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Dataset Record — provenance container
# ---------------------------------------------------------------------------

@dataclass
class DatasetRecord:
    """
    Immutable provenance record for a single dataset load event.
    Every field is written to catalog.json.
    """
    dataset_id:          str                       # unique slug, e.g. "seo-data-dive-2025"
    display_name:        str
    source_url:          str
    license:             str
    is_synthetic:        bool
    download_date:       str                       # ISO-8601
    version:             str                       # e.g. "1.0" or HF commit hash
    n_rows_original:     int
    n_rows_after_clean:  int
    columns_original:    List[str]
    columns_mapped:      List[str]
    target_model:        str                       # which ML model this feeds
    preprocessing_steps: List[str] = field(default_factory=list)
    statistics:          Dict[str, Any] = field(default_factory=dict)
    limitations:         str = ""
    notes:               str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    def save_to_catalog(self):
        """Append or update this record in catalog.json."""
        catalog = []
        if CATALOG_PATH.exists():
            with open(CATALOG_PATH) as f:
                catalog = json.load(f)
        # Remove old entry with same dataset_id if present
        catalog = [r for r in catalog if r.get("dataset_id") != self.dataset_id]
        catalog.append(self.to_dict())
        with open(CATALOG_PATH, "w") as f:
            json.dump(catalog, f, indent=2, default=str)
        logger.info(f"Catalog updated: {self.dataset_id}")


# ---------------------------------------------------------------------------
# Core ingestion utilities
# ---------------------------------------------------------------------------

class DatasetIngestion:
    """
    Static helpers for loading, validating, and cataloguing datasets.
    """

    @staticmethod
    def load_hf_dataset(
        hf_path: str,
        split: str = "train",
        columns: Optional[List[str]] = None,
        max_rows: Optional[int] = None,
        cache_to_parquet: bool = True,
    ) -> pd.DataFrame:
        """
        Load a HuggingFace dataset into a Pandas DataFrame.

        Args:
            hf_path:            HuggingFace dataset identifier, e.g. "goker/comp-serp-data-v2"
            split:              Dataset split to load (default: "train")
            columns:            If specified, select only these columns
            max_rows:           Limit rows for development/testing
            cache_to_parquet:   Save a local Parquet cache for offline use

        Returns:
            pd.DataFrame with original data, unmodified
        """
        from datasets import load_dataset as hf_load

        slug = hf_path.replace("/", "_").replace("-", "_")
        cache_file = CACHE_DIR / f"{slug}_{split}.parquet"

        if cache_file.exists():
            logger.info(f"Loading from cache: {cache_file}")
            df = pd.read_parquet(cache_file)
        else:
            logger.info(f"Downloading: {hf_path} split={split}")
            ds = hf_load(hf_path, split=split)
            df = ds.to_pandas()
            if cache_to_parquet:
                df.to_parquet(cache_file, index=False)
                logger.info(f"Cached to {cache_file}")

        if columns:
            missing = [c for c in columns if c not in df.columns]
            if missing:
                raise ValueError(f"Missing columns in {hf_path}: {missing}")
            df = df[columns]

        if max_rows:
            df = df.head(max_rows)

        return df

    @staticmethod
    def load_svmlight(
        file_path: str,
        n_features: int = 136,
    ) -> pd.DataFrame:
        """
        Load an SVMlight-format file (used by MSLR-WEB10K/WEB30K).

        SVMlight format:
            <relevance_label> qid:<query_id> 1:<feat1> 2:<feat2> ... 136:<featN>

        Returns:
            DataFrame with columns: label, qid, f1..f{n_features}
        """
        from sklearn.datasets import load_svmlight_file
        X, y = load_svmlight_file(file_path, n_features=n_features, query_id=True)
        import scipy.sparse as sp
        X_dense = X.toarray() if sp.issparse(X) else X
        feature_cols = [f"f{i}" for i in range(1, n_features + 1)]
        df = pd.DataFrame(X_dense, columns=feature_cols)
        df.insert(0, "label", y.astype(int))
        # query_id is embedded: load_svmlight_file returns it via query_id=True
        # It's returned as the 3rd element when query_id=True; re-load
        X2, y2, qids = load_svmlight_file(file_path, n_features=n_features,
                                            query_id=True)
        df.insert(1, "qid", qids.astype(int))
        return df

    @staticmethod
    def validate_schema(df: pd.DataFrame, required_cols: List[str], dataset_name: str):
        """Raise if any required column is missing."""
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            raise ValueError(
                f"[{dataset_name}] Missing required columns: {missing}\n"
                f"Available: {df.columns.tolist()}"
            )

    @staticmethod
    def remove_duplicates(df: pd.DataFrame, subset: Optional[List[str]] = None,
                           log_prefix: str = "") -> tuple[pd.DataFrame, int]:
        """Remove duplicate rows. Returns (cleaned_df, n_removed)."""
        n_before = len(df)
        df = df.drop_duplicates(subset=subset).reset_index(drop=True)
        n_removed = n_before - len(df)
        if n_removed:
            logger.info(f"{log_prefix} Removed {n_removed:,} duplicates")
        return df, n_removed

    @staticmethod
    def clip_outliers(df: pd.DataFrame, col: str,
                       low_pct: float = 0.5, high_pct: float = 99.5) -> pd.DataFrame:
        """
        Clip numeric column to [low_pct, high_pct] percentile range.
        Does NOT silently modify — logs the operation.
        """
        lo = df[col].quantile(low_pct / 100)
        hi = df[col].quantile(high_pct / 100)
        n_clipped = int(((df[col] < lo) | (df[col] > hi)).sum())
        df = df.copy()
        df[col] = df[col].clip(lo, hi)
        logger.info(f"  Clipped {col}: [{lo:.2f}, {hi:.2f}], {n_clipped} values adjusted")
        return df

    @staticmethod
    def describe_dataframe(df: pd.DataFrame) -> Dict[str, Any]:
        """Return serialisable summary statistics for catalog storage."""
        stats: Dict[str, Any] = {
            "n_rows": len(df),
            "n_cols": len(df.columns),
            "columns": df.columns.tolist(),
            "null_counts": df.isnull().sum().to_dict(),
            "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        }
        for col in df.select_dtypes(include=[np.number]).columns:
            stats[f"{col}_mean"] = round(float(df[col].mean()), 4)
            stats[f"{col}_std"]  = round(float(df[col].std()),  4)
            stats[f"{col}_min"]  = round(float(df[col].min()),  4)
            stats[f"{col}_max"]  = round(float(df[col].max()),  4)
        return stats

    @staticmethod
    def tag_synthetic(df: pd.DataFrame) -> pd.DataFrame:
        """
        Add a _data_source column = 'synthetic' to every row.
        Required by policy — synthetic and real data must NEVER be mixed
        without explicit provenance tagging.
        """
        df = df.copy()
        df["_data_source"] = "synthetic"
        return df

    @staticmethod
    def tag_real(df: pd.DataFrame, dataset_id: str) -> pd.DataFrame:
        """Add a _data_source column = dataset_id to every row."""
        df = df.copy()
        df["_data_source"] = f"real:{dataset_id}"
        return df
