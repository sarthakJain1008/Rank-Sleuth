# DEVELOPMENT_ROADMAP.md
# RankScope — Development Roadmap

---

## Phase 0 — Project Recovery ✅ IN PROGRESS

- [x] Inspect existing codebase
- [x] Create PROJECT_STATUS.md
- [x] Create SYSTEM_ARCHITECTURE.md
- [x] Create DEVELOPMENT_ROADMAP.md
- [x] Fix crawler __init__.py import bug
- [ ] Generate first Alembic migration
- [ ] Switch to PostgreSQL (Docker)
- [ ] Verify all services import cleanly

---

## Phase 1 — Working MVP

**Goal:** A working Streamlit dashboard with real SERP data, keyword tracking, and ranking history.

- [ ] PostgreSQL running via Docker Compose
- [ ] Alembic migration applied (`alembic upgrade head`)
- [ ] Website/project onboarding in Streamlit
- [ ] Manual keyword entry
- [ ] SERP rank check (DataForSEO live or mock)
- [ ] Ranking stored in `ranking_history`
- [ ] SEO Visibility Score calculated and displayed
- [ ] Basic competitor comparison (by domain)
- [ ] Streamlit premium UI (dark sidebar, metric cards, Plotly charts)

---

## Phase 2 — Google Integrations

- [ ] Google Search Console OAuth + performance data
- [ ] PageSpeed Insights API (Core Web Vitals)
- [ ] Google Ads Keyword Planner (search volume)
- [ ] Display actual GSC clicks/impressions alongside estimates

---

## Phase 3 — SEO Intelligence

- [ ] Keyword research (suggestions, difficulty, CPC)
- [ ] Search intent classification (ML Model 1)
- [ ] Keyword clustering (ML Model 2)
- [ ] SERP Explorer (inspect SERP records per keyword)
- [ ] Technical SEO crawler (crawled_pages + audit_issues)
- [ ] Content opportunity analysis

---

## Phase 4 — Competitor & Backlink Intelligence

- [ ] Competitor keyword gap analysis
- [ ] Backlink provider integration (DataForSEO backlinks or Majestic)
- [ ] Competitor backlink comparison

---

## Phase 5 — ML Intelligence

- [ ] Ranking opportunity predictor (ML Model 3)
- [ ] Trend forecasting (ML Model 4 — requires 60+ days of data)
- [ ] ML model evaluation display (accuracy, F1, confusion matrix)

---

## Phase 6 — Production UI Polish

- [ ] All Streamlit pages polished
- [ ] Empty states for no-data scenarios
- [ ] Loading spinners and progress indicators
- [ ] Error states for API failures
- [ ] Mobile-responsive layout

---

## Phase 7 — Reports & Monitoring

- [ ] Scheduled rank tracking (daily/weekly/monthly)
- [ ] PDF/CSV export
- [ ] Email/webhook notifications
- [ ] Historical comparison reports

---

## Priority Order for Phase 1

1. Fix Python 3.11 as interpreter
2. Fix crawler import bug  
3. Start Docker PostgreSQL
4. Run Alembic migration
5. Build `services/visibility_score.py`
6. Build Streamlit frontend skeleton
7. Build website/project onboarding page
8. Build keyword tracker page with SERP check
9. Build overview dashboard with charts
10. Write unit tests for visibility score + calculator
