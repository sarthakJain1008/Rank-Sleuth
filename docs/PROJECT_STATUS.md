# PROJECT_STATUS.md
# RankSleuth / RankScope — Project Status

> Generated: 2026-11-22  
> Phase: 0 — Project Recovery & Documentation

---

## What This Project Is

An SEO Visibility Intelligence Platform (working title: **RankSleuth**, product name: **RankScope**).

It tracks Google keyword rankings, measures SEO visibility, compares competitor performance, audits technical SEO, and surfaces ML-powered SEO insights through a Streamlit dashboard.

---

## Repository Location

`/Users/sarthakjain/RankSleuth`  
GitHub: `sarthakJain1008/Rank-Sleuth` (private)

---

## Git History

| Commit | Message |
|---|---|
| `acdb594` | `feat: initial project scaffold with FastAPI auth (login, register, JWT)` |

**1 commit total.** The project is in early development. The commit message understates what has been built since — many more files were added after the initial commit without being pushed to GitHub.

---

## What Is Already Built & Reusable

### ✅ Backend Auth (Complete, Working)
- `main.py` — FastAPI app entry point
- `backend/auth/routes.py` — `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- `backend/auth/service.py` — business logic (email exists, password hash)
- `backend/auth/controller.py` — serialization layer
- `backend/auth/schema.py` — `RegisterRequest`, `LoginRequest`, `TokenResponse`, `UserResponse`
- `utility/jwt_handler.py` — HS256 JWT creation/validation
- `utility/password_handler.py` — bcrypt hashing
- `utility/dependencies.py` — `get_current_user()` FastAPI dependency
- `repository/user_repository.py` — `get_by_id`, `get_by_email`, `create`, `email_exists`

### ✅ Database Models (Written, Not Migrated)
20 SQLAlchemy ORM models in `database/models/`:

| # | Model | Table |
|---|---|---|
| 1 | User | users |
| 2 | Project | projects |
| 3 | Domain | domains |
| 4 | Competitor | competitors |
| 5 | CrawlJob | crawl_jobs |
| 6 | CrawledPage | crawled_pages |
| 7 | Keyword | keywords |
| 8 | KeywordMetric | keyword_metrics |
| 9 | KeywordSource | keyword_sources |
| 10 | SerpSnapshot | serp_snapshots |
| 11 | SerpResult | serp_results |
| 12 | RankingPosition | ranking_positions |
| 13 | RankingHistory | ranking_history |
| 14 | Backlink | backlinks |
| 15 | BacklinkHistory | backlink_history |
| 16 | TrafficEstimate | traffic_estimates |
| 17 | SeoAudit | seo_audits |
| 18 | AuditIssue | audit_issues |
| 19 | ScheduledJob | scheduled_jobs |
| 20 | ApiUsageLog | api_usage_logs |

**Status:** Models written. No Alembic migration has been generated yet. Database is currently SQLite (dev default).

### ✅ Alembic (Configured, No Migration Yet)
- `alembic.ini` — present
- `alembic/env.py` — imports all models, reads `DATABASE_URL_SYNC` from env
- `alembic/versions/` — empty (no migration generated)

### ✅ SERP Services (Written, Importable)
- `services/serp/base.py` — `BaseSerpProvider`, `SerpResponse`, `SerpOrganicResult` dataclasses
- `services/serp/dataforseo.py` — Full DataForSEO integration (httpx + Basic Auth + retry)
- `services/serp/serpapi.py` — SerpApi fallback provider
- `services/serp/mock_provider.py` — Mock provider for testing (zero API cost)
- `services/serp/provider_factory.py` — `get_serp_provider()` auto-selector

### ✅ Ranking Calculator (Written, Tested)
- `services/ranking/calculator.py` — `find_domain_ranking()` with www-stripping + subdomain matching

### ✅ Traffic Estimator (Written)
- `services/traffic/estimator.py` — CTR curve model, always marks estimates as estimates

### ✅ Crawler (Written, Not Importable Yet)
- `services/crawler/validator.py` — SSRF-safe URL validation (blocks private IPs)
- `services/crawler/fetcher.py` — Rate-limited HTTP fetcher with robots.txt checking
- `services/crawler/parser.py` — HTML parser (BeautifulSoup)
- `services/crawler/__init__.py` — **BUG: eagerly imports fetcher, fails if httpx not installed**

### ✅ SEO Audit Analyzer
- `services/audit/analyzer.py` — Technical SEO issue detection

### ✅ Infrastructure Config
- `docker-compose.yml` — PostgreSQL + Redis + backend + Celery + frontend
- `backend/Dockerfile` — Python 3.12 slim
- `requirements.txt` — Full dependency list (updated)

### ❌ Not Yet Built
- Streamlit frontend (empty React scaffold exists, unused)
- SEO Visibility Score calculator
- Google Search Console integration
- PageSpeed Insights integration
- Background task workers (Celery tasks — directories exist, empty)
- Tests (directories exist, empty)
- ML models (not started)
- Documentation (docs/ directory empty)
- First Alembic migration
- Project/domain API routes (backend/projects, backend/domains, etc. — directories exist, empty)

---

## Critical Issues to Fix

| # | Issue | Severity | Fix |
|---|---|---|---|
| 1 | `services/crawler/__init__.py` eagerly imports `PageFetcher`, fails if httpx not installed | Medium | Make imports lazy |
| 2 | No Alembic migration generated | High | Run `alembic revision --autogenerate` |
| 3 | `.env` still uses SQLite | High | Switch to PostgreSQL or document SQLite-first approach |
| 4 | Frontend is empty React scaffold (wrong stack) | High | Replace with Streamlit |
| 5 | No tests exist | Medium | Write unit tests |
| 6 | `requirements.txt` lists Python 3.14 as default interpreter (broken pyexpat) | High | Use Python 3.11 |

---

## Environment

| Component | Status |
|---|---|
| Python 3.11 | ✅ Available at `/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11` |
| Python 3.14 | ⚠️ Has pyexpat bug — do not use for this project |
| PostgreSQL 16 | ✅ Installed via Homebrew |
| Docker | ✅ Available |
| Node.js 24 | ✅ Available (not needed for Streamlit stack) |
| GitHub CLI | ✅ Authenticated as `sarthakJain1008` |
