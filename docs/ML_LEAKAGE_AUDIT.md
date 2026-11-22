# ML Leakage Audit Report
## RankSleuth — Opportunity Predictor (Real Data Version)
> Audited: 2026-11-22 | Auditor: RankSleuth ML Pipeline Review

---

## Executive Summary

**The GPT-identified leakage concern is VALID and CONFIRMED.**

The existing model achieves ~99.5% ROC-AUC **not because it has learned genuine SEO opportunity patterns, but because two of its input features directly encode the target variable's decision rule.** This is classic target leakage. The model is not useful for real prediction.

---

## 1. Target Definition (Exact Code)

```python
# From ml/data/adapters/seo_data_dive.py lines 177–183
out["is_opportunity"] = (
    (out["current_position"] >= 4) &   # ← RULE 1: position range
    (out["current_position"] <= 20) &  # ← RULE 1: position range
    (seo_class_numeric == 1)           # ← RULE 2: seo_classification
).astype(int)
```

**Target = 1 when:** `position ∈ [4, 20]` AND `seo_classification ∈ {probably_optimized, most_probably_optimized}`

---

## 2. Feature Matrix Leakage Audit

| Feature | Source Column | Leakage? | Severity | Reason |
|---------|--------------|----------|----------|--------|
| `current_position` | `position` | ✅ **DIRECT** | 🔴 CRITICAL | Is literally Rule 1 of target. Model sees `position >= 4 AND position <= 20` → predicts 1. |
| `ctr` | Derived from `current_position` via Sistrix curve | ✅ **INDIRECT** | 🔴 CRITICAL | Is a deterministic function of `current_position`. Provides the exact same information. |
| `keyword_difficulty` | `100 - keyword_optimization_score` | ⚠️ PARTIAL | 🟡 MODERATE | `keyword_optimization_score` is part of `seo_classification` derivation — may carry signal from Rule 2. Needs investigation. |
| `content_length` | `content_length_score` | ✅ SAFE | 🟢 OK | Independent page-level feature. |
| `backlinks` | `internal_link_count` | ✅ SAFE | 🟢 OK | Independent structural feature. |
| `page_speed_score` | `loading_time` → inverted | ✅ SAFE | 🟢 OK | Independent technical feature. |
| `keyword_length` | `len(query.split())` | ✅ SAFE | 🟢 OK | Query-level structural feature. |
| `https_flag` | `https` column | ✅ SAFE | 🟢 OK | Binary technical feature. |
| `has_canonical` | `canonical` column | ✅ SAFE | 🟢 OK | Binary technical feature. |
| `has_sitemap` | `sitemap` column | ✅ SAFE | 🟢 OK | Binary technical feature. |

### Verdict: 2 features are directly/indirectly leaking the target. 1 is partially suspect.

---

## 3. Why the 99.5% ROC-AUC is Meaningless

The model is essentially learning:

```python
if 4 <= current_position <= 20:   # exact target rule
    predict = 1
else:
    predict = 0
```

A 3-line `if` statement can replicate this. The XGBoost trees are simply encoding this decision boundary — not discovering any genuine relationship between SEO features and ranking improvement potential.

**Rule-based baseline (no ML needed):**
```python
pred = ((current_position >= 4) & (current_position <= 20)).astype(int)
# Expected accuracy vs. our label: ~82%+ — close to model performance on non-SEO-class rows
```

---

## 4. Data Split Issue

The current split uses `train_test_split(..., random_state=42)` on deduplicated `(query, url)` pairs. However:

- **No temporal splitting** — the dataset has no timestamp column, so temporal leakage cannot be evaluated.
- **No query-level grouping** — the same domain could appear in both train and test sets under different queries. This inflates CV scores because the model may memorise domain-level patterns.
- **No future labels** — the dataset is a single snapshot, not a longitudinal series. "Will this page improve in 30 days?" cannot be answered without time-series data.

---

## 5. Dataset Limitations (SEO-Data-Dive-2025)

| Limitation | Impact |
|-----------|--------|
| Rankings from **Bing**, not Google | Cannot generalise to Google SEO |
| **Single snapshot** — no timestamps | Cannot build future-ranking prediction |
| `search_volume`, `impressions`, `clicks` not available | Most valuable SEO features absent |
| `position_trend` not available | Cannot detect improving/declining pages |
| `loading_time` has corrupt negatives (~1.5% of rows) | Introduces noise in `page_speed_score` |
| `seo_classification` is Bing/third-party label | May not reflect Google quality signals |

---

## 6. What the Model IS and IS NOT

| Claim | True? |
|-------|-------|
| "Model predicts SEO opportunities" | ❌ It predicts position range 4-20 |
| "99.5% ROC-AUC reflects real-world predictive ability" | ❌ It reflects target leakage |
| "Model discovered SEO feature relationships" | ❌ It learned position-based decision rules |
| "Model is a useful baseline for comparison" | ✅ Yes — as a rule-based classifier baseline |
| "Dataset provenance is documented" | ✅ Yes |
| "Bing ≠ Google limitation is disclosed" | ✅ Yes |

---

## 7. Recommended Fix

### Immediate: Remove leaked features

**Features to drop:** `current_position`, `ctr`  
**Features to keep:** `keyword_difficulty`, `content_length`, `backlinks`, `page_speed_score`, `keyword_length`, `https_flag`, `has_canonical`, `has_sitemap`

**New target (leakage-free):** Use `seo_classification` alone as a proxy for "is this page well-optimised enough to be an opportunity?" — without encoding the position range in the target.

OR: Use a completely different target — e.g., predict `seo_classification` from the remaining 8 features. This avoids leakage entirely.

### Future: Longitudinal data collection

To answer "will this page improve its ranking?" you need:

1. Run SERP checks for the same keywords at T=0 and T+30 days
2. The **future label** = `position_at_T30 < position_at_T0`
3. Use only T=0 features for prediction

This requires the SERP collection pipeline to store timestamped ranking snapshots — which the `ranking_history` table in RankSleuth's DB is already designed for.

---

## 8. Preserved Artifacts

The existing trained model is **preserved** at:
- `ml/saved_models/opportunity_predictor_real.joblib`
- `ml/saved_models/opportunity_predictor_real_rf.joblib`

These are labelled as **"rule-based classifier baseline"** — not genuine future-ranking predictors.

---

## 9. Next Implementation Steps

1. **Build `ml/train_opportunity_predictor_leakage_free.py`** — drops `current_position` + `ctr`, uses `seo_classification` as target, reports PR-AUC alongside ROC-AUC
2. **Build `services/serp/scheduler.py`** — daily SERP snapshot job that writes to `ranking_history` table
3. **After 30+ days of data**: Build `ml/train_future_ranker.py` — genuine temporal prediction

---

> **This audit report confirms the GPT-identified concern is correct. The ~99.5% ROC-AUC should NOT be reported as predictive accuracy. The fix is straightforward: remove 2 leaked features and redefine the target to avoid encoding the position range.**
