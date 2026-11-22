"""
Streamlit application entry point for RankScope.

Run with:
  python3.11 -m streamlit run frontend/app.py --server.port 8501

The app connects to the FastAPI backend for data operations.
For development, it can also use direct service calls.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st

# ── Page config must be first Streamlit call ─────────────────────────────────
st.set_page_config(
    page_title="RankScope — SEO Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": "RankScope — AI-Powered SEO Visibility Intelligence Platform",
    },
)

# ── Load custom CSS ───────────────────────────────────────────────────────────
css_path = os.path.join(os.path.dirname(__file__), "styles", "main.css")
if os.path.exists(css_path):
    with open(css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ── Sidebar navigation ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="sidebar-logo">
        <span class="logo-icon">📊</span>
        <span class="logo-text">RankScope</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    page = st.selectbox(
        "Navigate",
        [
            "🏠  Overview",
            "🌐  Websites",
            "🔑  Keyword Tracker",
            "🔍  Keyword Research",
            "📋  SERP Explorer",
            "⚔️   Competitors",
            "🔧  Website Audit",
            "📝  Content Intelligence",
            "🔗  Backlink Intelligence",
            "🤖  ML Insights",
            "📄  Reports",
            "⚙️   Settings",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown(
        "<div class='sidebar-footer'>"
        "<small>RankScope v1.0 · Phase 1 MVP</small>"
        "</div>",
        unsafe_allow_html=True,
    )

# ── Route to page ─────────────────────────────────────────────────────────────
page_key = page.split("  ", 1)[-1].strip()

if page_key == "Overview":
    from pages.overview import render
    render()
elif page_key == "Websites":
    from pages.websites import render
    render()
elif page_key == "Keyword Tracker":
    from pages.keyword_tracker import render
    render()
elif page_key == "Keyword Research":
    from pages.keyword_research import render
    render()
elif page_key == "SERP Explorer":
    from pages.serp_explorer import render
    render()
elif page_key == "Competitors":
    from pages.competitors import render
    render()
elif page_key == "Website Audit":
    from pages.website_audit import render
    render()
elif page_key == "Content Intelligence":
    from pages.content_intelligence import render
    render()
elif page_key == "Backlink Intelligence":
    from pages.backlink_intelligence import render
    render()
elif page_key == "ML Insights":
    from pages.ml_insights import render
    render()
elif page_key == "Reports":
    from pages.reports import render
    render()
elif page_key == "Settings":
    from pages.settings import render
    render()
