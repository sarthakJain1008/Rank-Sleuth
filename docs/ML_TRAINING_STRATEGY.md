# ML Training Strategy

**Project:** RankSleuth / RankScope — SEO Visibility Intelligence Platform  
**Last Updated:** 2026-11-22  
**Scope:** SEO visibility tracking only. No AEO, GEO, or AI search monitoring in this phase.

---

## Table of Contents

1. [Principles](#principles)
2. [Data Hierarchy](#data-hierarchy)
3. [Model Inventory](#model-inventory)
4. [Model-to-Dataset Mapping](#model-to-dataset-mapping)
5. [Training Pipeline Architecture](#training-pipeline-architecture)
6. [Synthetic Data Policy](#synthetic-data-policy)
7. [Evaluation Standards](#evaluation-standards)
8. [Training Commands](#training-commands)
9. [Model Versioning](#model-versioning)
10. [What We Do NOT Claim](#what-we-do-not-claim)

---

## Principles

1. **Real data first.** When a suitable real dataset exists, use it. Synthetic data is for testing and fallback only.
2. **Provenance always.** Every dataset load is logged with source, license, download date, and preprocessing steps in `ml/data/catalog.json`.
3. **No silent mixing.** Synthetic and real records are never combined in the same training or test split without explicit tagging and separate reporting.
4. **No invented labels.** If a dataset lacks a required label, the label is not fabricated. A documented alternative is used instead.
5. **No false claims.** Performance on synthetic test sets is never presented as real-world model accuracy.
6. **License compliance.** Every dataset's license is verified before use. AGPL, non-commercial, and restricted datasets are flagged clearly.

---

## Data Hierarchy

```
Priority 1 — Real user GSC data (connected accounts)
  → Most accurate for that specific user's website
  → Stored in PostgreSQL ranking_history, serp_snapshot tables
  → Available from Phase 2 onwards

Priority 2 — Real public datasets (pre-downloaded)
  → SEO Data Dive 2025 (CC BY 4.0, Bing SERP, 87k rows) ← ACTIVE
  → MSLR-WEB10K (Microsoft Research, requires manual download)
  → MS MARCO / BEIR (non-commercial, Phase 5)

Priority 3 — Synthetic data (ml/data/dataset.py)
  → Zero API cost, always available
  → Used for: unit tests, CI, demos, edge-case validation
  → Every record tagged _data_source = "synthetic"
  → Never used as a primary training source when real data is available
```

---

## Model Inventory

| Model | File | Algorithm | Status |
|-------|------|-----------|--------|
| Search Intent Classifier | `ml/intent/classifier.py` | TF-IDF + Logistic Regression | ✅ Built — synthetic training data |
| Keyword Clusterer (TF-IDF) | `ml/clustering/keyword_clusterer.py` | KMeans + TF-IDF | ✅ Built — real + synthetic queries |
| Keyword Clusterer (Semantic) | `ml/clustering/keyword_clusterer.py` | Sentence Transformers + HDBSCAN | ✅ Built — real + synthetic queries |
| Opportunity Predictor (synthetic) | `ml/train_opportunity_predictor.py` | XGBoost + Random Forest | ✅ Built — synthetic only |
| Opportunity Predictor (real) | `ml/train_opportunity_predictor_real.py` | XGBoost + Random Forest | ✅ Built — real SEO-Data-Dive |
| Learning-to-Rank | `ml/ltr/` *(Phase 5)* | LambdaMART / XGBoost Rank | 📋 Planned — MSLR dataset |
| Content Relevance Model | `ml/relevance/` *(Phase 5)* | Cross-encoder / Bi-encoder | 📋 Planned — MS MARCO |
| Trend Forecaster | `ml/forecasting/` *(Phase 5)* | Prophet / LSTM | 📋 Planned — requires 60+ days real GSC data |

---

## Model-to-Dataset Mapping

### Search Intent Classifier

**Task:** Classify any keyword into Informational / Navigational / Commercial / Transactional.

**Ideal dataset:** Human-annotated web search queries with verified intent labels.

**Current situation:** No freely available, production-quality labelled intent dataset was identified that meets our license requirements. Specifically:
- Google's internal BERT training data: not public.
- ClueWeb22 labelled queries: expensive academic license.
- ORCAS-I (Bing click graph): intent labels inferred from clicks, not human-verified.

**Current approach:**
- Stage 1: Rule-based classifier (zero compute, instant, high precision on signal-rich queries)
- Stage 2: TF-IDF + Logistic Regression trained on **synthetic labelled data** (rule-generated)
- Stage 3 (Phase 3): Fine-tune `distilbert-base-uncased` on ORCAS dataset after license review

**Annotation workflow (when needed):**
If human-annotated data is required, the workflow is:
1. Export 1,000 real GSC queries from connected user accounts.
2. Annotate using 4-class scheme (Informational / Navigational / Commercial / Transactional).
3. Use IAA (Inter-Annotator Agreement) > 0.75 (Cohen's Kappa).
4. Store annotations in `ml/data/annotated/intent_labels.csv` with annotator ID and date.
5. Never mix unannotated or rule-generated labels into this set.

**Key constraint:** Never claim Stage 2 (synthetic-trained) model accuracy is real-world production accuracy.

---

### Keyword Clusterer

**Task:** Group tracked keywords into topical clusters.

**Real dataset used:** SEO-Data-Dive-2025 `query` column — 87,201 real search queries from Bing.

**Data pipeline:**
```python
from ml.data.adapters.seo_data_dive import load_for_keyword_clustering
df = load_for_keyword_clustering()      # 87,201 real queries, deduplicated
keywords = df["query"].tolist()
```

**Algorithm:**
- Stage 1: TF-IDF + KMeans (fast, low-resource, used in production)
- Stage 2: Sentence Transformers (`paraphrase-MiniLM-L6-v2`, 22M params) + HDBSCAN (better semantic quality, optional)

**Evaluation:** Silhouette score + manual cluster inspection (no ground-truth labels needed — unsupervised task).

**Limitation:** Queries are from Bing. For Google-specific query clustering, use real GSC data from connected user accounts.

---

### Ranking Opportunity Predictor

**Task:** Predict which tracked keywords are most likely to improve ranking with SEO effort.

**Real dataset:** SEO-Data-Dive-2025 — 87,201 rows, positions 1–20, SEO feature scores.

**Opportunity label definition (documented heuristic):**
```
is_opportunity = 1 when:
  AND  position ∈ [4, 20]       (not already #1–3, not too far back)
  AND  seo_classification ∈ {"probably_optimized", "most_probably_optimized"}
                                (page has good on-page SEO → content improvement could lift it)
```

**Features used (10, reduced from 11 due to data availability):**

| Feature | Source | Available in real data |
|---------|--------|------------------------|
| `current_position` | `position` | ✅ |
| `keyword_difficulty` | `100 - keyword_optimization_score` | ✅ |
| `content_length` | `content_length_score` | ✅ |
| `backlinks` | `internal_link_count` (proxy) | ✅ (proxy only) |
| `page_speed_score` | derived from `loading_time` | ✅ |
| `keyword_length` | `len(query.split())` | ✅ |
| `https_flag` | `https` | ✅ |
| `has_canonical` | `canonical` | ✅ |
| `has_sitemap` | `sitemap` | ✅ |
| `ctr` | Sistrix curve estimate | ✅ (estimated) |
| `search_volume` | — | ❌ Not in SEO-Data-Dive |
| `impressions` | — | ❌ Not in SEO-Data-Dive |
| `clicks` | — | ❌ Not in SEO-Data-Dive |
| `position_trend` | — | ❌ Not in SEO-Data-Dive |

**When GSC data is available:** Add `search_volume` (from DataForSEO), `impressions`, `clicks`, `position_trend` from connected user GSC → retrain on combined features.

**Models:** XGBoost (primary, 300 trees) + Random Forest (baseline, 200 trees).

**Evaluation:** Stratified 5-fold CV + 20% hold-out test set. ROC-AUC, F1, precision, recall.

---

### Learning-to-Rank (Phase 5)

**Task:** Rank a set of documents by predicted relevance for a given query.

**Dataset:** Microsoft MSLR-WEB10K — 136-feature query-document pairs, Bing relevance labels 0–4.

**Algorithm:** LambdaMART (via XGBoost `rank:ndcg` objective).

**Evaluation:** NDCG@1, NDCG@3, NDCG@5, NDCG@10, MAP — using provided 5-fold splits.

**Prerequisite:** Download from Microsoft Research and agree to license.

**Status:** 📋 Planned Phase 5. Adapter built (`ml/data/adapters/mslr.py`), no training yet.

---

### Content Relevance Model (Phase 5)

**Task:** Score how relevant a web page's content is to its target keyword.

**Dataset:** MS MARCO (via BEIR) — 8.84M passages, real Bing queries, binary relevance labels.

**Algorithm:** Cross-encoder (`cross-encoder/ms-marco-MiniLM-L-6-v2`, pre-trained) → fine-tune.

**Evaluation:** MRR@10, NDCG@10, Recall@100.

**Status:** 📋 Planned Phase 5. Adapter built (`ml/data/adapters/msmarco.py`), no training yet.

**License constraint:** Non-commercial only. Review before any commercial deployment.

---

### Trend Forecaster (Phase 5)

**Task:** Forecast keyword ranking position trend over 90–180 days.

**Required data:** 60+ days of real historical ranking observations per keyword (from our `ranking_history` table).

**Algorithm:** Facebook Prophet or LSTM.

**Status:** 📋 Requires real user data accumulation. Cannot be trained on synthetic data meaningfully.

---

## Training Pipeline Architecture

```
ml/
├── data/
│   ├── dataset.py          ← Synthetic generator (fallback, testing)
│   ├── ingestion.py        ← Reusable ingestion utilities + DatasetRecord
│   ├── catalog.json        ← Auto-updated provenance registry
│   ├── cache/              ← Parquet cache of downloaded HF datasets
│   └── adapters/
│       ├── seo_data_dive.py ← SEO-Data-Dive → OpportunityPredictor features
│       ├── mslr.py          ← MSLR SVMlight → LTR arrays
│       └── msmarco.py       ← MS MARCO → relevance pairs
├── intent/
│   └── classifier.py       ← IntentClassifier (TF-IDF + LR)
├── clustering/
│   └── keyword_clusterer.py ← TFIDF+KMeans, SentenceTransformers+HDBSCAN
├── opportunity/
│   └── predictor.py        ← RankingOpportunityPredictor (XGBoost + RF)
├── saved_models/           ← Persisted .joblib artefacts
├── train_intent_classifier.py          ← Run in terminal (synthetic)
├── train_keyword_clusterer.py          ← Run in terminal (synthetic)
├── train_opportunity_predictor.py      ← Run in terminal (synthetic fallback)
└── train_opportunity_predictor_real.py ← Run in terminal (REAL DATA FIRST)
```

---

## Synthetic Data Policy

| Permitted use | Not permitted use |
|--------------|------------------|
| ✅ Unit testing ML pipeline code | ❌ Reporting as real-world accuracy |
| ✅ CI/CD without network access | ❌ Presenting to users as production metrics |
| ✅ Edge-case stress testing | ❌ Mixing with real data without provenance tag |
| ✅ Demonstrating UI/UX workflows | ❌ Training a model that will score real user data |
| ✅ Fallback when API is unavailable | ❌ Publishing benchmark results |

**Enforcement mechanisms:**
- Every synthetic row: `_data_source = "synthetic"`
- Every real row: `_data_source = "real:<dataset_id>"`
- Training scripts detect data source and print warning banner if synthetic
- `DatasetRecord.is_synthetic = True/False` is logged to `catalog.json`

---

## Evaluation Standards

| Model type | Required metrics |
|-----------|-----------------|
| Binary classification | Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix |
| Multi-class classification | Per-class P/R/F1, Macro-F1, Confusion Matrix |
| Regression | MAE, RMSE, R² |
| Learning-to-rank | NDCG@1/3/5/10, MAP |
| Clustering | Silhouette score + manual cluster inspection |
| Relevance | MRR@10, NDCG@10, Recall@100 |

**Data leakage prevention:**
- Scaler fitted on training split only, applied to test.
- No test data information used in feature engineering decisions.
- Cross-validation uses `StratifiedKFold` with `shuffle=True, random_state=42`.
- Train/test split: 80/20, stratified by label.

---

## Training Commands

Run each from `/Users/sarthakjain/RankSleuth` in your terminal so you can see all metrics:

```bash
# Model 1: Intent Classifier (synthetic data)
python3.11 ml/train_intent_classifier.py

# Model 2: Keyword Clusterer (synthetic + real queries)
python3.11 ml/train_keyword_clusterer.py

# Model 3a: Opportunity Predictor (synthetic fallback)
python3.11 ml/train_opportunity_predictor.py

# Model 3b: Opportunity Predictor (REAL DATA — SEO-Data-Dive-2025, 87k rows)
python3.11 ml/train_opportunity_predictor_real.py
```

---

## Model Versioning

Each saved model at `ml/saved_models/` is versioned by:
- Filename suffix: `_real` = trained on real data, no suffix = synthetic
- `catalog.json` entry: `download_date`, `n_rows_original`, `preprocessing_steps`
- When retraining: increment version in filename (e.g. `_v2.joblib`)

---

## What We Do NOT Claim

> [!CAUTION]
> - We do NOT claim our models predict Google ranking positions with known accuracy.
> - We do NOT claim Bing relevance labels (MSLR) represent Google ranking signals.
> - We do NOT claim third-party SEO scores (seo_score in SEO-Data-Dive) are official Google quality signals.
> - We do NOT mix estimated CTR values with measured GSC CTR data.
> - We do NOT present synthetic test-set performance as real-world model accuracy.
> - We do NOT use MS MARCO for any commercial deployment without reviewing Microsoft's license.
> - We do NOT invent intent labels for queries that lack human annotation.
