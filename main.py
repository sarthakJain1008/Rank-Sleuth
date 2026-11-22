import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database.base import Base
from database.connection import engine

# Import all models so SQLAlchemy can discover tables before create_all()
import database.models.user                  # noqa: F401
import database.models.password_reset_token  # noqa: F401
import database.models.site                  # noqa: F401
import database.models.keyword               # noqa: F401
import database.models.rank_snapshot         # noqa: F401

# Import all route modules
from backend.auth.routes import router as auth_router
from backend.sites.routes import router as sites_router
from backend.keywords.routes import router as keywords_router

load_dotenv()

# ── Create all DB tables on startup (no migrations needed for dev) ────────────
Base.metadata.create_all(bind=engine)

# ── Initialize FastAPI app ────────────────────────────────────────────────────
app = FastAPI(
    title="RankSleuth API",
    description="Backend API for RankSleuth — keyword rank tracking with JWT authentication.",
    version="1.0.0",
    docs_url="/docs",      # Swagger UI
    redoc_url="/redoc",    # ReDoc UI
)

# ── CORS Middleware ───────────────────────────────────────────────────────────
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register Routers ──────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(sites_router)
app.include_router(keywords_router)


# ── Health Check ─────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "app": "RankSleuth API"}
