"""
Adapter: MS MARCO / BEIR
=========================
Loads MS MARCO (via BEIR) for content relevance and semantic matching experiments.

Dataset facts:
  Corpus   : BeIR/msmarco  (8.8M passages, _id + title + text)
  Queries  : BeIR/msmarco  (queries split, 6,980 dev queries)
  Qrels    : BeIR/msmarco-qrels (query-id, corpus-id, score=1)

License:
  MS MARCO is non-commercial research only.
  Quoted from Microsoft: "Licensed for non-commercial research purposes only."
  Do NOT use for training a commercial retrieval product.

Intended use in RankSleuth:
  - Query-to-content relevance scoring (Phase 5)
  - Training a semantic similarity model for content intelligence
  - NOT for SERP ranking prediction (different task)

IMPORTANT CONSTRAINTS:
  - qrel score=1 means "relevant", no graded levels beyond binary in BEIR split.
  - Use ONLY for semantic/content research, not for simulating Google positions.
  - Non-commercial only — cannot be used if RankSleuth becomes a paid product
    without reviewing Microsoft's licensing terms.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional, Tuple

import pandas as pd

from ml.data.ingestion import DatasetIngestion, DatasetRecord

logger = logging.getLogger(__name__)

DATASET_ID   = "ms-marco-beir"
SOURCE_URL   = "https://huggingface.co/datasets/BeIR/msmarco"
LICENSE      = "Non-Commercial Research Only (Microsoft MS MARCO License)"
HF_CORPUS    = "BeIR/msmarco"
HF_QRELS     = "BeIR/msmarco-qrels"


def load_queries(max_rows: Optional[int] = None) -> pd.DataFrame:
    """
    Load MS MARCO dev queries.

    Returns:
        DataFrame with columns: _id (query_id), text (query string), _data_source
    """
    df = DatasetIngestion.load_hf_dataset(HF_CORPUS, split="queries", max_rows=max_rows)
    df, _ = DatasetIngestion.remove_duplicates(df, subset=["_id"], log_prefix=DATASET_ID)
    return DatasetIngestion.tag_real(df, DATASET_ID)


def load_corpus_sample(max_rows: int = 100_000) -> pd.DataFrame:
    """
    Load a sample of the MS MARCO passage corpus (8.8M total — sample for dev).

    Returns:
        DataFrame with columns: _id, title, text, _data_source
    """
    df = DatasetIngestion.load_hf_dataset(HF_CORPUS, split="corpus", max_rows=max_rows)
    df, _ = DatasetIngestion.remove_duplicates(df, subset=["_id"], log_prefix=DATASET_ID)
    return DatasetIngestion.tag_real(df, DATASET_ID)


def load_qrels(split: str = "validation") -> pd.DataFrame:
    """
    Load relevance judgements (qrels).

    Args:
        split: "train" (502k pairs) or "validation" (6.9k pairs)

    Returns:
        DataFrame with columns: query-id, corpus-id, score, _data_source
    """
    df = DatasetIngestion.load_hf_dataset(HF_QRELS, split=split)
    return DatasetIngestion.tag_real(df, DATASET_ID)


def build_relevance_dataset(
    max_queries: int = 5_000,
    max_passages: int = 50_000,
    record_provenance: bool = True,
) -> Tuple[pd.DataFrame, DatasetRecord]:
    """
    Build a (query, passage, relevance) DataFrame for training a relevance scorer.

    Returns joined DataFrame with:
        query_id, query_text, corpus_id, passage_text, relevance (0 or 1)

    Strategy:
        1. Load dev qrels (positive pairs)
        2. For each positive pair, sample 4 negative passages (not in qrels)
        3. This creates a 1:4 positive:negative ratio typical for relevance training
    """
    import numpy as np
    rng = np.random.default_rng(42)

    logger.info("Loading MS MARCO queries...")
    queries = load_queries(max_rows=max_queries)
    logger.info(f"  {len(queries):,} queries loaded")

    logger.info("Loading MS MARCO passage corpus sample...")
    corpus = load_corpus_sample(max_rows=max_passages)
    logger.info(f"  {len(corpus):,} passages loaded")

    logger.info("Loading MS MARCO qrels (validation)...")
    qrels = load_qrels(split="validation")
    logger.info(f"  {len(qrels):,} qrel pairs loaded")

    # Join positives
    q_map  = queries.set_index("_id")["text"].to_dict()
    c_map  = corpus.set_index("_id")["text"].to_dict()
    pos_records = []
    all_corpus_ids = list(c_map.keys())

    for _, row in qrels.iterrows():
        qid = str(row["query-id"])
        cid = str(row["corpus-id"])
        q_text = q_map.get(qid)
        c_text = c_map.get(cid)
        if q_text and c_text:
            pos_records.append({
                "query_id": qid, "query_text": q_text,
                "corpus_id": cid, "passage_text": c_text,
                "relevance": 1,
            })

    # Sample negatives (passages NOT in positive set for this query)
    neg_records = []
    pos_cids_per_query = qrels.groupby("query-id")["corpus-id"].apply(set).to_dict()
    for rec in pos_records[:min(len(pos_records), max_queries)]:
        qid = rec["query_id"]
        pos_set = pos_cids_per_query.get(qid, set())
        candidates = [c for c in all_corpus_ids if c not in pos_set]
        if len(candidates) >= 4:
            sampled = rng.choice(candidates, size=4, replace=False)
            for cid in sampled:
                neg_records.append({
                    "query_id": qid, "query_text": rec["query_text"],
                    "corpus_id": cid, "passage_text": c_map[cid],
                    "relevance": 0,
                })

    df = pd.DataFrame(pos_records + neg_records)
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    df = DatasetIngestion.tag_real(df, DATASET_ID)

    n_pos = int(df["relevance"].sum())
    n_neg = int((1 - df["relevance"]).sum())

    record = DatasetRecord(
        dataset_id=DATASET_ID,
        display_name="MS MARCO (via BEIR) — Content Relevance",
        source_url=SOURCE_URL,
        license=LICENSE,
        is_synthetic=False,
        download_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        version="beir-v1",
        n_rows_original=len(qrels),
        n_rows_after_clean=len(df),
        columns_original=["_id", "text", "query-id", "corpus-id", "score"],
        columns_mapped=df.columns.tolist(),
        target_model="ContentRelevanceModel (Phase 5)",
        preprocessing_steps=[
            f"Loaded {len(queries):,} queries, {len(corpus):,} passages, {len(qrels):,} qrels",
            "Joined positive qrel pairs (relevance=1)",
            "Sampled 4 hard negatives per positive pair (relevance=0)",
            "Shuffled combined dataset",
        ],
        statistics={
            "n_positive_pairs": n_pos,
            "n_negative_pairs": n_neg,
            "pos_neg_ratio": f"1:{round(n_neg/max(1,n_pos), 1)}",
        },
        limitations=(
            "MS MARCO is Bing-sourced; relevance labels are crowd-sourced, not Google signals. "
            "Non-commercial license only — review before any commercial deployment. "
            "BEIR split uses binary relevance (0/1) only. "
            "Negatives are randomly sampled, not hard negatives from actual SERP."
        ),
        notes="For Phase 5 content intelligence only.",
    )

    if record_provenance:
        record.save_to_catalog()

    return df, record
