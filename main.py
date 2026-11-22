"""
RankSleuth / RankScope — FastAPI Application Entry Point
"""
import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database.base import Base
from database.connection import engine

# ── Import all models so SQLAlchemy discovers tables ──────────────────────────
import database.models.user                   # noqa: F401
import database.models.password_reset_token   # noqa: F401
import database.models.site                   # noqa: F401
import database.models.keyword                # noqa: F401
import database.models.rank_snapshot          # noqa: F401
import database.models.project                # noqa: F401
import database.models.domain                 # noqa: F401
import database.models.competitor             # noqa: F401
import database.models.keyword_metric         # noqa: F401
import database.models.keyword_source         # noqa: F401
import database.models.serp_snapshot          # noqa: F401
import database.models.serp_result            # noqa: F401
import database.models.ranking_position       # noqa: F401
import database.models.ranking_history        # noqa: F401
import database.models.crawl_job              # noqa: F401
import database.models.crawled_page           # noqa: F401
import database.models.seo_audit              # noqa: F401
import database.models.audit_issue            # noqa: F401
import database.models.backlink               # noqa: F401
import database.models.backlink_history       # noqa: F401
import database.models.traffic_estimate       # noqa: F401
import database.models.scheduled_job          # noqa: F401
import database.models.api_usage_log          # noqa: F401

# ── Import all route modules ───────────────────────────────────────────────────
# Legacy sync routes (auth, sites, keywords)
from backend.auth.routes      import router as auth_router
from backend.sites.routes     import router as sites_router
from backend.keywords.routes  import router as keywords_router

# New async routes
from backend.projects.routes     import router as projects_router
from backend.domains.routes      import router as domains_router
from backend.rankings.routes     import router as rankings_router
from backend.competitors.routes  import router as competitors_router
from backend.audits.routes       import router as audits_router
from backend.reports.routes      import router as reports_router

load_dotenv()

# ── Create all DB tables on startup (dev only; use Alembic in production) ─────
Base.metadata.create_all(bind=engine)

# ── Initialize FastAPI app ────────────────────────────────────────────────────
app = FastAPI(
    title="RankSleuth API",
    description=(
        "RankSleuth — SEO Visibility Intelligence Platform.\n\n"
        "**Important:** Rankings and traffic figures are SERP observations and estimates. "
        "They are NOT sourced from Google Search Console, Google Analytics, or any private account.\n\n"
        "Visibility scores are RankScope-computed estimates — NOT official Google metrics."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS Middleware ───────────────────────────────────────────────────────────
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:8501").split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register Routers ──────────────────────────────────────────────────────────
# Auth & legacy
app.include_router(auth_router)
app.include_router(sites_router)
app.include_router(keywords_router)

# New SEO intelligence modules
app.include_router(projects_router)
app.include_router(domains_router)
app.include_router(rankings_router)
app.include_router(competitors_router)
app.include_router(audits_router)
app.include_router(reports_router)


# ── Health Check ─────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": "RankSleuth API",
        "version": "2.0.0",
        "disclaimer": (
            "Rankings and traffic data are SERP observations and estimates only. "
            "Not sourced from Google Search Console or any private analytics account."
        ),
    }


@app.get("/api/routes", tags=["Health"])
def list_routes():
    """List all registered API routes (useful for frontend development)."""
    return [
        {"path": route.path, "methods": list(route.methods), "name": route.name}
        for route in app.routes
        if hasattr(route, "methods")
    ]
