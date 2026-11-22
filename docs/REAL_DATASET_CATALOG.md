# Real Dataset Catalog

**Project:** RankSleuth / RankScope — SEO Visibility Intelligence Platform  
**Last Updated:** 2026-11-22  
**Purpose:** Authoritative registry of every real (non-synthetic) dataset used in ML training.

> [!IMPORTANT]
> Synthetic and real records are NEVER mixed in the same training or evaluation run.
> Performance reported on real test sets is labelled `[REAL]`. Performance on synthetic test sets is labelled `[SYNTHETIC]` and is NOT reported as real-world model accuracy.

---

## Table of Contents

1. [Dataset A — SEO Data Dive 2025](#dataset-a--seo-data-dive-2025)
2. [Dataset B — Comprehensive SERP Data v2](#dataset-b--comprehensive-serp-data-v2)
3. [Dataset C — Microsoft MSLR-WEB10K / WEB30K](#dataset-c--microsoft-mslr-web10k--web30k)
4. [Dataset D — MS MARCO / BEIR](#dataset-d--ms-marco--beir)
5. [Dataset Status Summary](#dataset-status-summary)

---

## Dataset A — SEO Data Dive 2025

| Property | Value |
|----------|-------|
| **Dataset ID** | `seo-data-dive-2025` |
| **Display name** | SEO Data Dive Data Challenge 2025 |
| **Source** | https://huggingface.co/datasets/searchstudies/SEO-Data-Dive-Data-Challenge-2025 |
| **License** | CC BY 4.0 |
| **Size** | 87,201 rows, 52 columns |
| **Format** | CSV / Parquet (via HuggingFace datasets library) |
| **Splits** | train only |
| **Download method** | `datasets.load_dataset()` — auto-cached to `ml/data/cache/` |
| **Training status** | ✅ **Integrated** — `ml/data/adapters/seo_data_dive.py` |
| **Target model** | Ranking Opportunity Predictor |

### Actual Columns (confirmed by direct inspection)

| Column | Type | Description |
|--------|------|-------------|
| `result` | int | Internal result ID |
| `url` | str | Full URL of the SERP result |
| `main` | str | Root domain URL |
| `position` | int | SERP ranking position (1–20) |
| `title` | str | Page `<title>` tag |
| `description` | str | Meta description |
| `searchengine` | str | Bing variant (Bing_DE, Bing_EN, etc.) |
| `query` | str | Search query that produced this result |
| `created_at` | str | Timestamp of observation |
| `seo_score` | str→float | Third-party composite SEO score (0–100) |
| `seo_classification` | str | most_probably_optimized / probably_optimized / probably_not_optimized / most_probably_not_optimized |
| `canonical` | float | 1=canonical tag present |
| `category_content_quality` | float | Content quality score (0–100) |
| `category_meta_elements` | float | Meta elements score (0–100) |
| `category_technical_seo` | float | Technical SEO score (0–100) |
| `category_user_experience` | float | UX score (0–100) |
| `content_length_score` | float | Content length quality (0–100) |
| `description_score` | float | Meta description quality (0–100) |
| `external_link_count` | float | Number of external links |
| `heading_structure_score` | float | H1–H6 structure score |
| `https` | bool | Site uses HTTPS |
| `image_optimization_score` | float | Image optimisation score |
| `internal_link_count` | float | Number of internal links |
| `keyword_optimization_score` | float | Keyword usage score (0–100) |
| `link_quality_score` | float | Link quality metric |
| `loading_time` | float | Page load time in seconds (has corrupt negatives — clipped) |
| `navigation_score` | float | Navigation UX score |
| `robots_txt` | float | 1=robots.txt accessible |
| `sitemap` | float | 1=sitemap accessible |
| `title_score` | float | Title tag quality (0–100) |
| `social_tags_score` | float | OG/Twitter card score |
| `url_length` | float | URL character length |
| `viewport` | float | 1=viewport meta tag present |
| `wordpress` | float | 1=site uses WordPress |

**seo_classification distribution (actual):**
```
most_probably_optimized      53,869  (61.8%)
probably_optimized           28,383  (32.5%)
probably_not_optimized        3,152   (3.6%)
most_probably_not_optimized     468   (0.5%)
```

**Position distribution:** min=1, max=20, mean=10.5, std=5.8

### How We Map to Our Feature Schema

| Our Feature | Source Column | Transformation |
|-------------|--------------|----------------|
| `current_position` | `position` | Direct (int 1–20) |
| `keyword_difficulty` | `keyword_optimization_score` | `100 - score` (inverted) |
| `content_length` | `content_length_score` | Direct (0–100) |
| `backlinks` | `internal_link_count` | Closest proxy (true backlinks unavailable) |
| `page_speed_score` | `loading_time` | `100 - clip(loading_time, 0, 10) × 10` |
| `keyword_length` | `query` | `len(query.split())` |
| `https_flag` | `https` | bool → int |
| `has_canonical` | `canonical` | 0/1 |
| `has_sitemap` | `sitemap` | 0/1 |
| `ctr` | `position` | Sistrix CTR curve estimate |
| `is_opportunity` | `position` + `seo_classification` | position 4–20 AND probably/most_probably_optimized |

### Limitations

> [!WARNING]
> - Rankings are from **Bing**, not Google. These are general web search signals, not confirmed Google ranking factors.
> - `seo_score` is computed by a third-party tool (the dataset authors), not by Google. Never present as official Google quality signal.
> - `loading_time` has corrupt large negative values in ~1.5% of rows (measurement artifact) — clipped to [0, p99.5].
> - `search_volume`, `impressions`, `clicks`, and `position_trend` are **NOT available** in this dataset.
> - CTR is estimated, not measured.
> - `is_opportunity` label is a documented heuristic, not human-annotated ground truth.

### Preprocessing Requirements

```python
# 1. Load via adapter
from ml.data.adapters.seo_data_dive import load_for_opportunity_predictor
df, record = load_for_opportunity_predictor()

# 2. All preprocessing is handled inside the adapter:
#    - seo_score coerced str→float
#    - Null rows dropped
#    - loading_time clipped to [0, p99.5]
#    - Duplicate (query, url) pairs removed
#    - _data_source tag added ("real:seo-data-dive-2025")
```

### Training Status

| Use | Status |
|-----|--------|
| Opportunity Predictor (primary) | ✅ Integrated |
| Keyword Clustering (queries) | ✅ Integrated |
| Intent Classifier | ⚠️ Partial — queries available but no intent labels |
| SERP position analysis | ✅ Available |

---

## Dataset B — Comprehensive SERP Data v2

| Property | Value |
|----------|-------|
| **Dataset ID** | `comp-serp-data-v2` |
| **Display name** | Comprehensive SERP Data v2 |
| **Source** | https://huggingface.co/datasets/goker/comp-serp-data-v2 |
| **License** | MIT |
| **Training status** | ⛔ **Temporarily unavailable** |

### Status

This dataset uses a custom loading script format (`task.toml`) that the current HuggingFace `datasets` library version cannot parse. Error: `No task.toml or instruction.md files found`.

**Known columns (from research):**
- `html_size_bytes`, `ttfb_ms`, `dom_content_loaded_ms`, `lcp_ms`, `cls`
- `char_count`, `word_count`, `flesch_reading_ease`
- Google vs Bing ranking position comparison
- Sentence-BERT semantic similarity features

**Resolution path:**
1. Contact dataset author to convert to Parquet format.
2. Or manually download and parse via raw HTTP.
3. Planned for Phase 3 integration once loading issue is resolved.

> [!NOTE]
> MIT license confirmed — no license barrier, only a technical loading issue.

---

## Dataset C — Microsoft MSLR-WEB10K / WEB30K

| Property | Value |
|----------|-------|
| **Dataset ID** | `mslr-web10k` / `mslr-web30k` |
| **Display name** | Microsoft Learning to Rank Web Dataset |
| **Source** | https://www.microsoft.com/en-us/research/project/mslr/ |
| **License** | Microsoft Research Data License — **Non-Commercial Research Only** |
| **Size** | WEB10K: ~1.2M pairs, WEB30K: ~3.8M pairs |
| **Format** | SVMlight text files |
| **Splits** | 5 pre-defined folds (Fold1–Fold5), each with train/vali/test |
| **Training status** | ⚠️ **Requires manual download + license agreement** |

### Actual Columns / Features

```
Row format: <relevance> qid:<id> 1:<val> 2:<val> ... 136:<val>

Column 1 : relevance label  — 0 (irrelevant), 1 (marginal), 2 (relevant),
                               3 (highly relevant), 4 (perfectly relevant)
Column 2 : qid              — numeric query ID
Columns 3–138 : 136 numeric features
```

**Feature groups (136 features total):**

| Feature range | Description |
|---------------|-------------|
| f1–f42 | Term match features (TF, IDF, BM25) across body/title/URL/anchor |
| f43–f45 | PageRank, HITS authority, HITS hub |
| f46–f48 | In-link count, out-link count |
| f49–f54 | URL depth, URL length, number of slashes |
| f55–f72 | Site CTR, quality scores, age, language match |
| f73–f96 | Query-level aggregate features |
| f97–f136 | Additional relevance and freshness features |

### How to Download (Manual, Required)

```bash
# 1. Visit and agree to license:
#    https://www.microsoft.com/en-us/research/project/mslr/

# 2. Download MSLR-WEB10K.zip (~0.59 GB compressed)
#    or MSLR-WEB30K.zip (~1.1 GB compressed)

# 3. Extract to:
mkdir -p /Users/sarthakjain/RankSleuth/ml/data/mslr/MSLR-WEB10K
# Place Fold1/ ... Fold5/ directories inside

# 4. Load via adapter:
from ml.data.adapters.mslr import load_fold
df, record = load_fold("/Users/sarthakjain/RankSleuth/ml/data/mslr/MSLR-WEB10K",
                        fold=1, split="train")
```

### Intended ML Model: Learning-to-Rank (Phase 5)

MSLR is the benchmark dataset for LambdaMART / LambdaRank / RankNet training.

**Target prediction:** Rank documents by relevance score for a given query.

**Evaluation metrics:** NDCG@1, NDCG@3, NDCG@5, NDCG@10, MAP.

### Limitations

> [!CAUTION]
> - **Labels are Bing relevance judgements, NOT Google ranking positions.** Never treat as equivalent.
> - 136 features are Bing-era signals and may not map to current Google factors.
> - Non-commercial research only. Contact Microsoft before any commercial deployment.
> - Requires explicit Microsoft license agreement. We do NOT auto-download.

---

## Dataset D — MS MARCO / BEIR

| Property | Value |
|----------|-------|
| **Dataset ID** | `ms-marco-beir` |
| **Display name** | MS MARCO (via BEIR benchmark) |
| **Source** | https://huggingface.co/datasets/BeIR/msmarco |
| **License** | **Non-Commercial Research Only** (Microsoft MS MARCO License) |
| **Corpus size** | 8.84M passages |
| **Queries** | 6,980 dev queries |
| **Qrels** | 7,437 validation, 502,939 train relevance pairs |
| **Format** | Parquet (via HuggingFace datasets library) |
| **Training status** | ⚠️ **Available but Phase 5 only** |

### Actual Columns

**Corpus split:**
```
_id    : str — unique passage identifier
title  : str — always empty for MS MARCO passages
text   : str — passage content
```

**Queries split:**
```
_id    : str — unique query identifier
text   : str — natural language query (real Bing search queries)
```

**Qrels (BeIR/msmarco-qrels):**
```
query-id   : str — matches queries._id
corpus-id  : str — matches corpus._id
score      : int — 1 = relevant passage (binary only in BEIR split)
```

### Intended ML Model: Content Relevance (Phase 5)

**Task:** Given a query and a passage, predict relevance score (0 or 1).

**Strategy:**
1. Load positive qrel pairs (relevance=1)
2. Sample 4 hard negatives per positive
3. Train bi-encoder or cross-encoder on (query, passage, relevance)

**Use in RankSleuth:**
- Train a content relevance model for the Content Intelligence module
- Identify whether a page's content is relevant to its target keywords
- NOT for SERP position prediction

### Limitations

> [!CAUTION]
> - Queries are from **Bing** search logs, not Google.
> - Relevance labels are **crowd-sourced** (MTurk), not authoritative editorial judgements.
> - Binary relevance only (BEIR split) — no graded levels.
> - Non-commercial license. Review before any commercial deployment.
> - Corpus contains 8.84M passages — loading full corpus requires significant RAM (>8GB).

---

## Dataset Status Summary

| Dataset | Rows | License | Auto-download | Adapter built | Model | Status |
|---------|------|---------|--------------|--------------|-------|--------|
| SEO Data Dive 2025 | 87,201 | CC BY 4.0 | ✅ Yes | ✅ Yes | Opportunity Predictor | ✅ **Active** |
| Comp SERP Data v2 | Unknown | MIT | ❌ Format issue | ❌ Pending | SERP Analysis | ⛔ Blocked |
| MSLR-WEB10K | ~1.2M | MS Research | ❌ Manual | ✅ Yes | Learning-to-Rank | ⚠️ Manual download |
| MS MARCO (BEIR) | 8.84M corpus | Non-commercial | ✅ Yes | ✅ Yes | Content Relevance | ⚠️ Phase 5 |
| Synthetic (generator) | Unlimited | Internal | ✅ Generated | ✅ Yes | All models (fallback) | ✅ Always available |

---

## Provenance Policy

Every dataset ingestion event creates a `DatasetRecord` written to `ml/data/catalog.json`:

```json
{
  "dataset_id": "seo-data-dive-2025",
  "display_name": "SEO Data Dive 2025",
  "source_url": "https://huggingface.co/...",
  "license": "CC BY 4.0",
  "is_synthetic": false,
  "download_date": "2026-11-22",
  "n_rows_original": 87201,
  "n_rows_after_clean": 85244,
  "preprocessing_steps": ["..."],
  "limitations": "Rankings from Bing, not Google...",
  "statistics": {"opportunity_rate_pct": 61.5}
}
```

**Rules:**
- Never mix `_data_source = "synthetic"` and `_data_source = "real:*"` in the same train/test split.
- Never report model performance on a synthetic test set as real-world accuracy.
- Always log the `download_date` and `version` for reproducibility.
- Never invent labels — if a dataset lacks intent labels, do not assign them without a documented labelling workflow.
