"""Settings page — API configuration and integration status."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
from components.ui import page_header, section_header, info_banner


def _check_integration(env_var: str) -> tuple[str, str]:
    val = os.getenv(env_var, "")
    if val and val not in ("your_dataforseo_login_email", "your_serpapi_key_here", "your_google_pagespeed_api_key"):
        return "✅ Configured", "badge-success"
    return "⚠️ Not configured", "badge-warning"


def render():
    page_header("Settings", "Configure API integrations and application settings")

    # ── Integration Status ─────────────────────────────────────────────────────
    section_header("API Integration Status")
    info_banner("API credentials are stored in .env — never entered through this UI for security.")

    integrations = [
        ("DataForSEO", "DATAFORSEO_LOGIN", "Primary SERP data provider", "https://dataforseo.com"),
        ("SerpApi", "SERPAPI_KEY", "Secondary SERP provider (optional)", "https://serpapi.com"),
        ("Google PageSpeed", "GOOGLE_PAGESPEED_API_KEY", "Core Web Vitals & performance", "https://developers.google.com/speed/docs/insights/v5/get-started"),
        ("Google Search Console", "GOOGLE_CLIENT_ID", "Authorized site performance data", "https://search.google.com/search-console"),
    ]

    for name, env_var, description, docs_url in integrations:
        status, badge_class = _check_integration(env_var)
        col1, col2, col3 = st.columns([2, 1, 2])
        with col1:
            st.markdown(f"**{name}**  \n<small style='color:#64748b'>{description}</small>", unsafe_allow_html=True)
        with col2:
            st.markdown(f'<span class="badge {badge_class}">{status}</span>', unsafe_allow_html=True)
        with col3:
            st.markdown(f"[📖 Documentation]({docs_url})")
        st.markdown("---")

    # ── SERP Provider ──────────────────────────────────────────────────────────
    section_header("Active SERP Provider")
    from services.serp.provider_factory import get_serp_provider
    provider = get_serp_provider()
    st.info(f"Current SERP provider: **{provider.get_provider_name()}**  \nSet `DATAFORSEO_LOGIN` + `DATAFORSEO_PASSWORD` in `.env` to switch to live data.")

    # ── Database ───────────────────────────────────────────────────────────────
    section_header("Database")
    db_url = os.getenv("DATABASE_URL", "sqlite:///./ranksleuth.db")
    db_type = "PostgreSQL" if "postgresql" in db_url else "SQLite (development)"
    st.info(f"Database: **{db_type}**  \nRun `docker compose up postgres -d` and set `DATABASE_URL` in `.env` to switch to PostgreSQL.")

    # ── Python interpreter ────────────────────────────────────────────────────
    section_header("Environment")
    import sys as _sys
    st.code(f"Python: {_sys.version}\nInterpreter: {_sys.executable}", language="text")
    if "3.14" in _sys.version:
        st.warning("⚠️ Python 3.14 detected. Use Python 3.11 to avoid pyexpat compatibility issues. Run with: `python3.11 -m streamlit run frontend/app.py`")
