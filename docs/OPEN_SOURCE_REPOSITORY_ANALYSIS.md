# Open-Source SEO Repository Analysis

**Prepared for:** RankSleuth / RankScope — SEO Visibility Intelligence Platform  
**Date:** 2026-11-22  
**Purpose:** Evaluate 7 open-source SEO repositories to identify reusable components, avoid reimplementing what already works, and focus our original development effort on the ML pipeline and unique visibility intelligence features.

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Repository Profiles](#repository-profiles)
3. [Feature Classification Matrix](#feature-classification-matrix)
4. [License Risk Assessment](#license-risk-assessment)
5. [Architecture Compatibility](#architecture-compatibility)
6. [Recommended Implementation Strategy](#recommended-implementation-strategy)
7. [What We Build Ourselves](#what-we-build-ourselves)

---

## Executive Summary

| Repo | Language | License | Stack Match | Recommendation |
|------|----------|---------|-------------|----------------|
| every-app/open-seo | TypeScript | Proprietary/EveryApp | ❌ None | Concept reference only |
| crawlseo/crawlseo | TypeScript/Next.js | Unknown | ❌ None | Algorithm reference only |
| towfiqi/serpbear | TypeScript/Next.js | ✅ MIT | ⚠️ Partial | Adapt ranking history pattern |
| CorgiCorner/bisibility | TypeScript | ⚠️ AGPL-3.0 | ⚠️ Partial | Architecture reference; AGPL risk |
| PhialsBasement/LibreCrawl | **Python/Flask** | ✅ MIT | ✅ **High** | **Adapt crawler and audit logic** |
| jfaccioli/seo-keyword-clusters | **Python** | ⛔ Restricted | ✅ High | **Reimplement the algorithm** (source off-limits commercially) |
| ViniciusStanula/Search-Console-API | **Python/Streamlit** | ✅ Open | ✅ **High** | **Adapt GSC batch fetch directly** |

**Key takeaway:**  
- Three repos share our Python stack — LibreCrawl, seo-keyword-clusters, and Search-Console-API.  
- Two of these (LibreCrawl + Search-Console-API) have compatible licenses for direct adaptation.  
- The keyword clustering algorithm must be reimplemented from scratch due to explicit commercial restrictions, but the technique (KMeans + TF-IDF → Sentence Transformers) is well-understood standard ML.  
- All TypeScript repos (open-seo, crawlseo, serpbear, bisibility) are architecturally incompatible with our Python/FastAPI/Streamlit stack and cannot be integrated — only referenced for ideas.

---

## Repository Profiles

---

### 1. every-app/open-seo

**URL:** https://github.com/every-app/open-seo  
**Tagline:** Self-hosted SEO alternative to Semrush/Ahrefs, integrated with the EveryApp/MCP ecosystem

#### Technology Stack
| Component | Technology |
|-----------|-----------|
| Language | TypeScript |
| Framework | Next.js (EveryApp platform) |
| Infrastructure | Cloudflare Workers, pnpm monorepo |
| Data providers | DataForSEO (primary), Google Search Console, Google Analytics 4 |
| AI features | OpenRouter API (SAM agent), MCP server hooks |
| Deployment | EveryApp CLI (`everyapp install`) |

#### Implemented Features
- Keyword research (DataForSEO-powered)
- Scheduled rank tracking
- Competitor profiling
- Backlink analysis
- Page-by-page technical site audits
- AI search visibility tracking (**out of our scope**)
- MCP server exposing SEO tools to AI coding agents
- Google Search Console + GA4 integration
- DataForSEO integration (DataForSEO API key required)

#### Database Structure
Not publicly documented. Likely Cloudflare D1 (SQLite-compatible) or Cloudflare KV given the serverless Workers architecture.

#### Maintenance Status
Active — recently released (2025–2026). Part of a growing commercial EveryApp ecosystem.

#### Integration Feasibility
❌ **Not feasible.** The entire stack (TypeScript, Cloudflare Workers, EveryApp platform) is incompatible with our Python/FastAPI/Streamlit architecture. The EveryApp platform is a proprietary deployment system that cannot be called as an API or imported as a Python library.

#### License Concern
No explicit open-source license found. The EveryApp platform is proprietary. **Do not reuse any source code.**

#### Verdict: **Concept Reference Only**

---

### 2. crawlseo/crawlseo

**URL:** https://github.com/crawlseo/crawlseo  
**Tagline:** Unified Google Search Console + technical crawler + Core Web Vitals dashboard

#### Technology Stack
| Component | Technology |
|-----------|-----------|
| Language | TypeScript |
| Framework | Next.js (App Router) |
| ORM | Prisma |
| Database | PostgreSQL |
| UI | Tailwind CSS + shadcn/ui |
| Deployment | Docker Compose |

#### Implemented Features
- Google Search Console OAuth sync (clicks, impressions, queries, landing pages)
- Deep site crawler — up to 2,000+ pages
  - **Breadth-First Search (BFS)** priority queue
  - `robots.txt` compliance via `robots-parser`
  - Concurrent fetching with `Promise.allSettled`
  - Per-host rate limiting (token bucket)
  - SHA-256 content hashing for duplicate detection
- Core Web Vitals (LCP, CLS, INP, TTFB) via PageSpeed Insights API
- SEO opportunity detection: striking-distance keywords, low CTR, content decay
- DataForSEO integration (optional, for search volume + keyword difficulty + backlinks)
- Multi-channel alerting (Email, Slack, Telegram, webhooks)
- Built-in MCP server for AI agent queries

#### Crawler Algorithm Patterns Worth Referencing (translate to Python)
```
1. BFS queue: discovered links first, then sitemap URLs
2. Promise.allSettled concurrent batch fetching (N workers)
3. Per-host rate limiter (token bucket pattern)
4. robots.txt parsed once per domain and cached in memory
5. SHA-256 of normalized content → duplicate detection
6. Redirect chains tracked and flagged (3xx loop detection)
```

#### Maintenance Status
Active and recently launched (2025).

#### Integration Feasibility
❌ TypeScript only — not importable.  
✅ Algorithm patterns are directly translatable to our Python `services/crawler/` module.

#### License Concern
License not confirmed. Treat as **unknown — do not copy source code**. Translate algorithms into Python independently.

#### Verdict: **Algorithm Reference — Translate BFS + SHA-256 Duplicate Detection to Python**

---

### 3. towfiqi/serpbear

**URL:** https://github.com/towfiqi/serpbear  
**Tagline:** Self-hosted Google keyword rank tracker  
**License:** ✅ **MIT**  
**Stars:** ~5,000+  
**Maintenance:** Active (2022–2025)

#### Technology Stack
| Component | Technology |
|-----------|-----------|
| Language | TypeScript |
| Framework | Next.js (full-stack) |
| ORM | Sequelize |
| Database | SQLite |
| SERP providers | SerpApi, SearchApi, ScrapingAnt, ScrapingRobot, HasData, custom proxies |
| Deployment | Docker |

#### Implemented Features
- Unlimited domains and keywords tracking
- Daily/weekly/monthly rank check scheduling
- Multiple SERP scraper strategies: Basic, Custom, Smart
- **Position history with compound unique index** (keywordId + date) — industry gold standard
- Google Ads API integration (search volume, keyword ideas from site content)
- Google Search Console integration (actual clicks, impressions, top queries)
- Email digest notifications (daily/weekly/monthly)
- CSV export
- Mobile PWA support
- Internal API layer for external dashboards

#### Database Schema (SQLite via Sequelize)
```
Domains:   id, domain, country, strategy
Keywords:  id, domainId, keyword, currentPosition, previousPosition, searchVolume
History:   id, keywordId, position, date
           UNIQUE INDEX (keywordId, date)   ← one record per keyword per day
```

#### Key Pattern: Ranking History Upsert
```python
# Our Python equivalent of SerpBear's SQLite upsert
# Apply this to our ranking_history table:
# INSERT INTO ranking_history (keyword_id, position, checked_at)
# ON CONFLICT (keyword_id, DATE(checked_at))
# DO UPDATE SET position = EXCLUDED.position
```

#### Integration Feasibility
❌ SQLite + TypeScript — not importable as a library.  
✅ **Ranking history upsert pattern** is directly applicable to our SQLAlchemy models.  
✅ **Multi-provider SERP abstraction** (Basic/Custom/Smart strategies) aligns with our `BaseSerpProvider` interface.

#### Verdict: **Adapt Pattern — Ranking History Upsert + Multi-Provider SERP Strategy**

---

### 4. CorgiCorner/bisibility

**URL:** https://github.com/CorgiCorner/bisibility  
**Tagline:** Self-hostable SEO platform — rank tracking, competitor analysis, keyword research, backlinks  
**License:** ⚠️ **AGPL-3.0**  
**Maintenance:** Active (2025–2026)

#### Technology Stack
| Component | Technology |
|-----------|-----------|
| Language | TypeScript |
| Database | PostgreSQL |
| Scheduling | Temporal (workflow orchestration) |
| SERP | DataForSEO (BYOK), SerpApi (BYOK) |
| Deployment | Docker |

#### Implemented Features
- Rank tracking by market and device
- Automated scheduling via Temporal workflows
- **Share of Voice (SoV)** calculation
- Competitor comparison (SoV-based)
- Keyword research (search volume, difficulty, trends, search intent)
- Backlink inspection (new/lost referring domains)
- Domain overview (organic visibility, ranked keywords, top pages)
- REST API, DataForSEO + SerpApi (BYOK)

#### Share of Voice Algorithm
```
SoV(domain) = Σ estimated_traffic(domain, kw) / Σ total_market_traffic(all_domains, kw) × 100
```
Where `estimated_traffic = CTR(position) × search_volume`. **This is the same formula our `services/visibility_score.py` already uses — confirming our approach is industry-standard.**

#### Integration Feasibility
❌ TypeScript stack — not importable.  
⚠️ **AGPL-3.0 — Zero code reuse permitted for SaaS products.**

#### License Concern
> **AGPL-3.0 is a "network copyleft" license.** Any web application or SaaS service incorporating AGPL-licensed code must release its ENTIRE source under AGPL when served to users over a network. Incorporating ANY code from this repo would force RankSleuth to become fully open-source under AGPL.  
>
> **Action: Architecture reference only. No code, no copy, no fork.**

#### Verdict: **Architecture Reference Only — AGPL-3.0 Prohibits Any Code Reuse**

---

### 5. PhialsBasement/LibreCrawl

**URL:** https://github.com/PhialsBasement/LibreCrawl  
**Tagline:** Open-source, web-based technical SEO crawler — alternative to Screaming Frog  
**License:** ✅ **MIT**  
**Maintenance:** Active (2024–2025)

#### Technology Stack
| Component | Technology |
|-----------|-----------|
| **Language** | **Python** ✅ |
| **Framework** | **Flask** ✅ |
| JS Rendering | **Playwright** ✅ |
| Multi-tenancy | Multi-session concurrent support |
| Memory mgmt | Real-time memory profiling (psutil/tracemalloc) |
| Output | CSV, JSON, XML export |
| Scale | 1M+ URLs, virtual scrolling frontend |

#### Implemented Features
- Full technical SEO crawl engine
  - Internal/external link discovery
  - Depth-level mapping
  - Sitemap processing
  - Redirect/canonical loop detection
- On-page extraction:
  - Title, meta description, H1–H6
  - Word count / thin content detection
  - Open Graph tags, Twitter Card tags
  - JSON-LD / Schema.org markup validation
  - hreflang tags
  - PageSpeed metrics
- JavaScript rendering via **Playwright** (SPAs: React, Vue, Angular)
- Multi-session concurrent crawls (per-job state isolation)
- Plugin/extension architecture
- Broken link detection, missing alt text, HTTP header analysis
- WAF/bot-block fingerprinting (Cloudflare, Akamai detection)
- 1M+ URL scale with memory profiling

#### Integration Feasibility
✅ **Python + Flask** — same ecosystem as our FastAPI backend.  
✅ The crawler extraction logic is **directly adaptable** to our `services/crawler/parser.py`.  
✅ Playwright integration pattern directly applicable to our planned JS-rendering support.  
✅ MIT license — no restrictions on commercial adaptation.

#### What We Adapt (MIT — Safe to Use)
1. Crawler extraction completeness checklist (all missing fields in our parser)
2. Playwright integration pattern for JS-heavy pages
3. Memory-safe crawl architecture (`psutil`/`tracemalloc` monitoring)
4. Multi-session crawl isolation → maps to our `crawl_job` database model
5. WAF detection heuristics

#### Verdict: ✅ **Adapt Selected Source Code — Highest Python Compatibility**

---

### 6. jfaccioli/seo-keyword-clusters

**URL:** https://github.com/jfaccioli/seo-keyword-clusters  
**Tagline:** GSC query clustering via KMeans + TF-IDF (academic/legacy prototype for SEOCluster.ai)  
**License:** ⛔ **Explicitly Restricted — Commercial Use Prohibited**  
**Maintenance:** Archived (2021–2022)

#### Technology Stack
| Component | Technology |
|-----------|-----------|
| **Language** | **Python** ✅ |
| Framework | Flask + Jinja2 |
| ML | Scikit-learn (`KMeans`, `TfidfVectorizer`) |
| Data | Pandas |
| Storage | SQLite |
| Notebook | Jupyter (`Keyword_Clustering.ipynb`) |

#### Implemented Features
- Google Search Console CSV import
- TF-IDF vectorization of search queries
- KMeans clustering (unsupervised, fixed K)
- TF-IDF based automatic cluster labeling
- Sample dataset included (`Queries.csv`)

#### Core Algorithm (Standard ML — Not Copyrightable)
```
1. Load GSC queries CSV
2. TfidfVectorizer.fit_transform(queries) → sparse matrix
3. KMeans(n_clusters=K).fit(tfidf_matrix)
4. For each cluster: re-run TF-IDF → top N terms → cluster label
5. Store assignments
```

#### License Concern — CRITICAL
The author **explicitly prohibits**:
- Commercial use
- Integration into SaaS products
- Replicating SEOCluster.ai features
- Redistribution of modified versions for business use

> **Do not use, import, fork, or copy any file from this repository.**

The *algorithm* (KMeans + TF-IDF) is a standard ML technique documented in thousands of papers. Only the specific source code is restricted. We reimplement independently using scikit-learn documentation.

#### Verdict: ⛔ **Reimplement Independently — Commercial Prohibition is Explicit**

---

### 7. ViniciusStanula/Search-Console-API

**URL:** https://github.com/ViniciusStanula/Search-Console-API  
**Tagline:** Streamlit + Google Search Console bulk data exporter (500k rows)  
**License:** ✅ **Open-source**  
**Maintenance:** Active (Streamlit Community Cloud hosted)

#### Technology Stack
| Component | Technology |
|-----------|-----------|
| **Language** | **Python** ✅ |
| **Framework** | **Streamlit** ✅ |
| **Charts** | **Plotly** ✅ |
| Data | Pandas |
| Auth | Google OAuth 2.0 (`.streamlit/secrets.toml`) |
| API | Google Search Console Search Analytics API |

#### Implemented Features
- Google OAuth 2.0 authentication flow in Streamlit
- **Batched API fetching: 25,000 rows/call → up to 500,000 total rows** (bypasses GSC 1,000-row UI limit)
- Multi-dimensional queries: Keywords, Pages, Pages-per-Keyword, Keywords-per-Page
- Filter by URL/keyword (contains, not contains, regex)
- 16-month historical data access
- Daily breakdown table view
- Interactive Plotly charts: Clicks, Impressions, CTR, Average Position trends
- Excel export

#### Core Pattern — Batched GSC Fetch (Directly Adaptable)
```python
def fetch_search_analytics_batched(service, site_url, start_date, end_date,
                                    dimensions, row_limit=25000, max_rows=500000):
    """
    Batch-paginates GSC Search Analytics API to fetch up to max_rows.
    Bypasses the 1,000-row GSC UI restriction.
    Pattern adapted from ViniciusStanula/Search-Console-API (open-source).
    """
    all_rows = []
    start_row = 0
    while len(all_rows) < max_rows:
        response = service.searchanalytics().query(
            siteUrl=site_url,
            body={
                "startDate": start_date,
                "endDate": end_date,
                "dimensions": dimensions,
                "rowLimit": row_limit,
                "startRow": start_row,
            }
        ).execute()
        rows = response.get("rows", [])
        if not rows:
            break
        all_rows.extend(rows)
        start_row += len(rows)
        if len(rows) < row_limit:
            break
    return all_rows
```

#### Integration Feasibility
✅ **Python + Streamlit + Plotly** — exact match with our frontend stack.  
✅ **Google OAuth pattern** directly applicable to our `services/gsc/` module.  
✅ **Batched fetch logic** is the production-proven approach for GSC bulk data.  
✅ No architectural impedance — works within our existing `frontend/` and `services/` structure.

#### Verdict: ✅ **Adapt Directly — Highest Priority Integration Target**

---

## Feature Classification Matrix

| Feature | Relevant Repo(s) | Classification | Specific Action |
|---------|-----------------|----------------|-----------------|
| **SERP collection** | serpbear, bisibility, open-seo | **Reuse our own** | We already built DataForSEO + mock provider; serpbear validates multi-provider pattern |
| **Ranking history (position per day)** | serpbear | **Adapt Pattern** | Add compound unique index (keyword_id + DATE) upsert to our `ranking_history` table |
| **Google Search Console OAuth** | Search-Console-API | **Adapt directly** | Port Python OAuth flow into `services/gsc/oauth.py` |
| **GSC bulk export (500k rows)** | Search-Console-API | **Adapt directly** | Port batched fetch loop into `services/gsc/batch_fetcher.py` |
| **GSC Streamlit dashboard charts** | Search-Console-API | **Adapt directly** | Port Plotly chart definitions into `frontend/pages/` |
| **Technical SEO crawling — extraction completeness** | LibreCrawl | **Adapt source code** | Extend `services/crawler/parser.py` with 15 missing fields |
| **JavaScript rendering (Playwright)** | LibreCrawl | **Adapt source code** | Add Playwright fallback in `services/crawler/fetcher.py` |
| **Memory-safe large-scale crawl** | LibreCrawl | **Adapt pattern** | Add `psutil`/`tracemalloc` monitoring in crawl workers |
| **SHA-256 duplicate page detection** | crawlseo | **Reimplement** | 1-line: `hashlib.sha256(normalized_content.encode()).hexdigest()` in parser |
| **BFS crawler queue** | crawlseo | **Reimplement** | Translate BFS pattern to Python `asyncio.Queue` |
| **Keyword clustering (KMeans + TF-IDF)** | seo-keyword-clusters | ⛔ **Reimplement** | Build `ml/clustering/keyword_clusterer.py` with standard scikit-learn independently |
| **Keyword clustering (semantic)** | None | **Reimplement** | Sentence Transformers + HDBSCAN for semantic grouping |
| **Search intent classification** | None | **Reimplement** | Build `ml/intent/classifier.py` — rule-based → TF-IDF+LR → BERT |
| **Share of Voice calculation** | bisibility | **Reuse our own** | Our `services/visibility_score.py` uses identical CTR-curve formula — bisibility confirms it |
| **SEO visibility score** | bisibility, crawlseo | **Reuse our own** | No change needed |
| **Competitor tracking** | serpbear, bisibility | **Reimplement** | Build `backend/competitors/` using our existing SERP provider |
| **Keyword research (volume, difficulty)** | open-seo, bisibility | **Integrate through API** | DataForSEO Labs API — no OSS alternative needed |
| **Backlink analysis** | bisibility, open-seo | **Integrate through API** | DataForSEO Backlinks API — Phase 4 |
| **Core Web Vitals** | crawlseo | **Integrate through API** | Google PageSpeed Insights API — already planned |
| **Striking-distance keyword detection** | crawlseo | **Reimplement** | Identify keywords ranked 11–20 in GSC data — 10-line Python |
| **Content decay detection** | crawlseo | **Reimplement** | Compare GSC CTR/impressions trend over 90-day windows |
| **Robots.txt compliance** | crawlseo, serpbear | **Reuse our own** | `services/crawler/fetcher.py` already handles this |
| **ML ranking opportunity predictor** | None | **Reimplement** | Build `ml/opportunity/predictor.py` using Random Forest / XGBoost |
| **ML trend forecasting** | None | **Reimplement** | Build `ml/forecasting/` using Prophet after 60+ days of real data |
| **Email/Slack alerting** | crawlseo, serpbear | **Reimplement** | Phase 5 — FastAPI background tasks + SMTP/Slack webhook |
| **CSV export** | serpbear | **Reimplement** | Trivial: Streamlit `st.download_button` + Pandas `to_csv()` |
| **AEO/AI visibility** | open-seo | ❌ **Not needed** | Out of scope for this phase |
| **MCP server** | open-seo, crawlseo | ❌ **Not needed (MVP)** | Phase 7 optional |

---

## License Risk Assessment

| Repo | License | Risk Level | Ruling |
|------|---------|-----------|--------|
| every-app/open-seo | Proprietary / EveryApp | 🔴 HIGH | No code reuse permitted |
| crawlseo/crawlseo | Unknown | 🟠 MEDIUM | No code reuse — algorithm translation only |
| towfiqi/serpbear | ✅ MIT | 🟢 LOW | Can adapt patterns freely |
| CorgiCorner/bisibility | ⚠️ AGPL-3.0 | 🔴 HIGH | No code reuse — AGPL would infect our entire codebase if SaaS |
| PhialsBasement/LibreCrawl | ✅ MIT | 🟢 LOW | Can adapt source code freely |
| jfaccioli/seo-keyword-clusters | ⛔ Explicitly restricted | 🔴 CRITICAL | Zero code reuse — commercial prohibition is explicit |
| ViniciusStanula/Search-Console-API | ✅ Open-source | 🟢 LOW | Can adapt source code and patterns freely |

> **AGPL Contamination Risk (bisibility):** AGPL-3.0 is a "network copyleft" license. Incorporating ANY code from an AGPL-licensed project into a web service requires releasing your entire application source code under AGPL. Do not copy, fork, or embed any code from `CorgiCorner/bisibility`.

> **Explicit Commercial Prohibition (seo-keyword-clusters):** The author explicitly prohibits commercial use, SaaS integration, and replication of SEOCluster.ai features. The algorithm (KMeans + TF-IDF) is a standard scikit-learn pattern and not copyrightable as an algorithm — only the specific source code is restricted. Reimplement independently using standard scikit-learn documentation.

---

## Architecture Compatibility

| Repo | Python | FastAPI/Flask | Streamlit | PostgreSQL | Verdict |
|------|--------|--------------|-----------|-----------|---------|
| every-app/open-seo | ❌ | ❌ | ❌ | ❌ | Incompatible |
| crawlseo/crawlseo | ❌ | ❌ | ❌ | ✅ (Prisma) | Incompatible |
| towfiqi/serpbear | ❌ | ❌ | ❌ | ❌ (SQLite) | Patterns only |
| CorgiCorner/bisibility | ❌ | ❌ | ❌ | ✅ | No use (AGPL) |
| PhialsBasement/LibreCrawl | **✅** | **✅ (Flask)** | ❌ | ❌ | **High compatibility** |
| jfaccioli/seo-keyword-clusters | **✅** | **✅ (Flask)** | ❌ | ❌ | **High (but restricted)** |
| ViniciusStanula/Search-Console-API | **✅** | ❌ | **✅** | ❌ | **High compatibility** |

---

## Recommended Implementation Strategy

### Immediate Priority — Adapt ViniciusStanula/Search-Console-API

Create `services/gsc/client.py`:

```python
# services/gsc/client.py
# Pattern adapted from ViniciusStanula/Search-Console-API (open-source)

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import pandas as pd
from typing import List

SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]

def get_gsc_service(credentials: Credentials):
    return build("searchconsole", "v1", credentials=credentials)

def fetch_search_analytics_batched(
    service,
    site_url: str,
    start_date: str,
    end_date: str,
    dimensions: List[str],
    row_limit: int = 25_000,
    max_rows: int = 500_000,
) -> pd.DataFrame:
    all_rows = []
    start_row = 0
    while len(all_rows) < max_rows:
        response = service.searchanalytics().query(
            siteUrl=site_url,
            body={
                "startDate": start_date,
                "endDate": end_date,
                "dimensions": dimensions,
                "rowLimit": row_limit,
                "startRow": start_row,
            }
        ).execute()
        rows = response.get("rows", [])
        if not rows:
            break
        all_rows.extend(rows)
        start_row += len(rows)
        if len(rows) < row_limit:
            break
    # Flatten to DataFrame
    records = []
    for row in all_rows:
        record = dict(zip(dimensions, row.get("keys", [])))
        record["clicks"] = row.get("clicks", 0)
        record["impressions"] = row.get("impressions", 0)
        record["ctr"] = row.get("ctr", 0.0)
        record["position"] = row.get("position", 0.0)
        records.append(record)
    return pd.DataFrame(records)
```

### Immediate Priority — Extend LibreCrawl Extraction Checklist

Audit `services/crawler/parser.py` against LibreCrawl's complete extraction fields:

| Field | Our parser.py | LibreCrawl | Action |
|-------|--------------|-----------|--------|
| Title | ✅ | ✅ | Done |
| Meta description | ✅ | ✅ | Done |
| H1/H2/H3 | ✅ | ✅ | Done |
| H4/H5/H6 | ❓ | ✅ | Add |
| JSON-LD / Schema.org | ❓ | ✅ | Add |
| hreflang tags | ❌ | ✅ | **Add** |
| Open Graph tags | ❌ | ✅ | **Add** |
| Twitter Card tags | ❌ | ✅ | Add |
| Word count | ❌ | ✅ | **Add** |
| Thin content flag (< 300 words) | ❌ | ✅ | **Add** |
| SHA-256 content hash | ❌ | ✅ | **Add** |
| Missing alt text count | ❌ | ✅ | **Add** |
| Redirect chain depth | ❌ | ✅ | Add in fetcher |
| WAF/bot-block detection | ❌ | ✅ | Add |

### Phase 3 ML — Independent Keyword Clustering Reimplementation

Build `ml/clustering/keyword_clusterer.py` using only standard scikit-learn:

```python
# ml/clustering/keyword_clusterer.py
# Original implementation — NOT derived from jfaccioli/seo-keyword-clusters
# Uses standard scikit-learn documentation patterns only

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
import numpy as np

def cluster_keywords_tfidf(keywords: list[str], n_clusters: int = 20) -> dict:
    """Stage 1: Fast TF-IDF based clustering (low resource)"""
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=5000)
    X = vectorizer.fit_transform(keywords)
    model = KMeans(n_clusters=min(n_clusters, len(keywords)), random_state=42, n_init=10)
    labels = model.fit_predict(X)
    # Auto-label clusters using top TF-IDF terms per cluster
    feature_names = vectorizer.get_feature_names_out()
    cluster_labels = {}
    for cluster_id in range(model.n_clusters):
        center = model.cluster_centers_[cluster_id]
        top_indices = center.argsort()[::-1][:3]
        cluster_labels[cluster_id] = " / ".join(feature_names[top_indices])
    return {"labels": labels.tolist(), "cluster_names": cluster_labels}

def cluster_keywords_semantic(keywords: list[str]) -> dict:
    """Stage 2: Semantic clustering with Sentence Transformers + HDBSCAN (higher quality)"""
    from sentence_transformers import SentenceTransformer
    import hdbscan
    model = SentenceTransformer("paraphrase-MiniLM-L6-v2")
    embeddings = model.encode(keywords, batch_size=64, show_progress_bar=False)
    clusterer = hdbscan.HDBSCAN(min_cluster_size=3, metric="cosine")
    labels = clusterer.fit_predict(embeddings)
    return {"labels": labels.tolist(), "embeddings": embeddings.tolist()}
```

---

## What We Build Ourselves

Based on this analysis, the following features have no suitable open-source equivalent and must be built as original RankSleuth work:

| Feature | Reason | Phase |
|---------|--------|-------|
| SEO Visibility Score | Already built; bisibility confirms our formula is correct | ✅ Done |
| Streamlit premium UI | Unique branding | ✅ Done |
| FastAPI backend modules | No OSS provides FastAPI SEO modules | Phase 1 |
| Competitor keyword gap analysis | Requires our SERP data + DB | Phase 2 |
| Striking-distance keyword detector | TypeScript in crawlseo — 10-line Python rewrite | Phase 2 |
| Content decay detector | 20-line statistical implementation | Phase 2 |
| ML Ranking Opportunity Predictor | No Python OSS equivalent | Phase 3 |
| Search Intent Classifier | No production-quality OSS in Python | Phase 3 |
| Semantic keyword clustering | Reimplement independently (seo-keyword-clusters restricted) | Phase 3 |
| ML Trend Forecasting | Requires 60+ days of our own historical data | Phase 5 |

---

## Action Summary

```
ADAPT (immediate):
  services/gsc/client.py           ← ViniciusStanula pattern (open-source)
  services/gsc/oauth.py            ← Google OAuth for Streamlit
  services/crawler/parser.py       ← Extend with LibreCrawl missing fields (MIT)
  services/crawler/fetcher.py      ← Add Playwright JS mode (LibreCrawl MIT)

VALIDATE (immediate):
  database/models/ranking.py       ← Confirm compound unique index on ranking_history
                                      (serpbear validates this pattern)

REIMPLEMENT INDEPENDENTLY (Phase 3):
  ml/clustering/keyword_clusterer.py  ← KMeans+TF-IDF using scikit-learn docs only
  ml/intent/classifier.py             ← Original multi-stage intent classifier
  ml/opportunity/predictor.py         ← Original Random Forest / XGBoost predictor

DO NOT TOUCH:
  ✗ bisibility — AGPL-3.0 (network copyleft, would force full OSS disclosure)
  ✗ seo-keyword-clusters — explicitly prohibits commercial use
  ✗ open-seo — proprietary EveryApp platform, TypeScript
  ✗ crawlseo — unknown license, TypeScript only
```

---

*Document generated: 2026-11-22. Sources: GitHub repository research, web analysis, architecture review.*
