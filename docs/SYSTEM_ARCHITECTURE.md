# SYSTEM_ARCHITECTURE.md
# RankScope — System Architecture

---

## Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     Streamlit Dashboard                         │
│   (Premium SaaS UI — Overview, Rank Tracker, SERP Explorer,    │
│    Competitor, Audit, Keywords, ML Insights, Reports)           │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP (REST)
┌──────────────────────────▼──────────────────────────────────────┐
│                      FastAPI Backend                            │
│  /auth  /api/projects  /api/domains  /api/keywords              │
│  /api/rankings  /api/competitors  /api/audits  /api/serp        │
└──────┬───────────────────┬────────────────────┬─────────────────┘
       │                   │                    │
┌──────▼──────┐  ┌─────────▼──────┐  ┌─────────▼──────────────┐
│  PostgreSQL │  │  Redis / Celery │  │  External API Layer    │
│  (20 tables)│  │  (async tasks)  │  │  DataForSEO            │
│  Alembic    │  │                 │  │  SerpApi               │
│  migrations │  │  Tasks:         │  │  PageSpeed Insights    │
└─────────────┘  │  - SERP checks  │  │  Google Search Console │
                 │  - Crawl jobs   │  │  Backlink provider     │
                 │  - Audits       │  └────────────────────────┘
                 └─────────────────┘
```

---

## Directory Structure

```
RankSleuth/
│
├── main.py                     ← FastAPI entry point
├── requirements.txt
├── docker-compose.yml
├── alembic.ini
├── .env / .env.example
│
├── backend/                    ← API route modules
│   ├── auth/                   ← ✅ register, login, JWT (COMPLETE)
│   ├── projects/               ← project CRUD
│   ├── domains/                ← domain/website management
│   ├── keywords/               ← keyword tracking
│   ├── rankings/               ← rank check + history
│   ├── competitors/            ← competitor comparison
│   ├── audits/                 ← SEO audit
│   └── reports/                ← domain reports
│
├── database/                   ← SQLAlchemy ORM
│   ├── base.py                 ← DeclarativeBase
│   ├── connection.py           ← async engine + get_db()
│   └── models/                 ← 20 ORM models (complete)
│
├── repository/                 ← data access layer
│   └── user_repository.py      ← ✅ COMPLETE
│
├── services/                   ← business logic
│   ├── serp/                   ← ✅ DataForSEO + SerpApi + Mock
│   ├── ranking/                ← ✅ calculator
│   ├── traffic/                ← ✅ CTR estimator
│   ├── crawler/                ← ✅ fetcher + parser + SSRF guard
│   ├── audit/                  ← ✅ technical SEO analyzer
│   ├── keywords/               ← extractor (needs expansion)
│   ├── competitors/            ← (stub)
│   ├── backlinks/              ← (stub)
│   └── ai/                     ← (stub — ML layer)
│
├── workers/                    ← Celery tasks
│   ├── celery_app.py
│   └── tasks/
│       ├── ranking_tasks.py
│       ├── crawl_tasks.py
│       └── audit_tasks.py
│
├── ml/                         ← ML models (Phase 5)
│   ├── intent/                 ← search intent classifier
│   ├── clustering/             ← keyword clustering
│   ├── opportunity/            ← ranking opportunity predictor
│   └── forecasting/            ← trend forecasting
│
├── frontend/                   ← Streamlit app
│   ├── app.py                  ← Streamlit entry point
│   ├── pages/                  ← one file per page
│   ├── components/             ← reusable UI components
│   ├── services/               ← API client calls
│   └── styles/                 ← custom CSS
│
├── alembic/                    ← DB migrations
│   ├── env.py
│   └── versions/
│
├── tests/                      ← pytest suite
│   ├── unit/
│   └── integration/
│
└── docs/                       ← documentation
```

---

## Data Flow: Keyword Rank Check

```
User submits keyword + domain
        │
        ▼
FastAPI POST /api/rankings/check
        │
        ▼
Celery Task: check_keyword_ranking
        │
        ├─→ get_serp_provider() → DataForSEO (live) or Mock (dev/test)
        │        └─→ SerpResponse (positions, URLs, domains)
        │
        ├─→ find_domain_ranking(serp_response, target_domain)
        │        └─→ {found, best_position, ranking_urls}
        │
        ├─→ UPSERT ranking_positions (current view)
        │
        └─→ INSERT ranking_history (immutable record)
                 └─→ change_type: new / improved / declined / stable / lost
```

---

## SEO Visibility Score Formula

```
Visibility Score = 100 × Σ(search_volume_i × CTR(position_i)) / Σ(search_volume_i)

CTR curve (desktop, v1):
  Position 1:  31.6%     Position 6:  4.5%
  Position 2:  15.8%     Position 7:  3.8%
  Position 3:   9.6%     Position 8:  3.0%
  Position 4:   7.2%     Position 9:  2.7%
  Position 5:   5.7%     Position 10: 2.3%
  Position 11-20: 1.0%   Position 21+: 0.1%

NOT FOUND in result depth → CTR = 0.0

Score range: 0–100
Stored with: score version, date, keyword set, location, device, data source
NOT an official Google metric.
```
