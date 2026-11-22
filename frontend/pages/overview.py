"""
Overview page — Main SEO dashboard.
Shows visibility score, keyword metrics, trend charts, and top keywords.
All data comes from the database via service calls.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from components.ui import (
    page_header, metric_card, visibility_score_card,
    section_header, estimate_banner, empty_state,
    ranking_trend_chart, visibility_trend_chart,
    keyword_distribution_chart, competitor_comparison_chart,
)


def _mock_overview_data():
    """Returns mock data when no real data is available. Clearly labelled as demo."""
    import random
    random.seed(42)
    dates = [(datetime.today() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(30, 0, -1)]
    scores = [round(max(0, min(100, 42 + i * 0.4 + random.uniform(-2, 2))), 1) for i in range(30)]
    return {
        "visibility_score": scores[-1],
        "total_keywords": 87,
        "keywords_top3": 12,
        "keywords_top10": 31,
        "keywords_top20": 54,
        "avg_position": 14.3,
        "improvements": 8,
        "declines": 5,
        "dates": dates,
        "scores": scores,
        "top_keywords": [
            {"keyword": "electrician services delhi", "position": 2, "volume": 8100, "change": -1, "url": "example.com/electrician"},
            {"keyword": "home repair services", "position": 5, "volume": 6600, "change": 3, "url": "example.com/repair"},
            {"keyword": "plumber near me", "position": 8, "volume": 22200, "change": 0, "url": "example.com/plumber"},
            {"keyword": "ac repair service", "position": 11, "volume": 14800, "change": 2, "url": "example.com/ac"},
            {"keyword": "carpenter services", "position": 15, "volume": 3600, "change": -3, "url": "example.com/carpenter"},
        ],
        "competitors": [
            {"domain": "target.com", "score": scores[-1], "is_target": True},
            {"domain": "competitor1.com", "score": 51.2, "is_target": False},
            {"domain": "competitor2.com", "score": 38.7, "is_target": False},
        ],
    }


def render():
    page_header(
        "SEO Overview",
        "Track your keyword visibility, ranking performance and SEO health",
    )

    # ── Website / Date Selectors ───────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
    with col1:
        website = st.selectbox(
            "Website",
            ["— Select a website —", "example.com (Demo)"],
            key="overview_website",
        )
    with col2:
        date_range = st.selectbox(
            "Date range",
            ["Last 30 days", "Last 7 days", "Last 90 days", "Last 6 months"],
            key="overview_daterange",
        )
    with col3:
        country = st.selectbox("Country", ["India", "United States", "United Kingdom", "Global"], key="overview_country")
    with col4:
        device = st.selectbox("Device", ["Desktop", "Mobile", "All"], key="overview_device")

    st.markdown("---")

    # ── No website selected ────────────────────────────────────────────────────
    if website == "— Select a website —":
        empty_state(
            "🌐",
            "No website selected",
            "Add a website in the Websites section to start tracking your SEO performance.",
            "Add Website",
        )
        return

    # ── Demo mode banner ───────────────────────────────────────────────────────
    if "Demo" in website:
        st.info("📊 **Demo mode** — Showing sample data. Connect a real website to see your actual rankings.", icon="📊")

    data = _mock_overview_data()

    # ── Top KPI Row ────────────────────────────────────────────────────────────
    col_score, col_kw, col_top3, col_top10, col_avg, col_up, col_down = st.columns(7)

    with col_score:
        visibility_score_card(data["visibility_score"], data["total_keywords"])

    with col_kw:
        metric_card("Total Keywords", f"{data['total_keywords']:,}", icon="🔑")

    with col_top3:
        metric_card(
            "Top 3",
            str(data["keywords_top3"]),
            delta=f"{data['keywords_top3']/data['total_keywords']*100:.0f}% of tracked",
            delta_type="up",
            icon="🥇",
        )

    with col_top10:
        metric_card(
            "Top 10",
            str(data["keywords_top10"]),
            delta=f"{data['keywords_top10']/data['total_keywords']*100:.0f}% of tracked",
            delta_type="up",
            icon="📈",
        )

    with col_avg:
        metric_card("Avg Position", f"{data['avg_position']:.1f}", icon="📊")

    with col_up:
        metric_card(
            "Improvements",
            str(data["improvements"]),
            delta="vs last period",
            delta_type="up",
            icon="⬆️",
        )

    with col_down:
        metric_card(
            "Declines",
            str(data["declines"]),
            delta="vs last period",
            delta_type="down",
            icon="⬇️",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Charts Row ─────────────────────────────────────────────────────────────
    chart_col1, chart_col2 = st.columns([2, 1])

    with chart_col1:
        section_header("Visibility Trend")
        fig = visibility_trend_chart(data["dates"], data["scores"])
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with chart_col2:
        section_header("Keyword Distribution")
        fig2 = keyword_distribution_chart(
            data["keywords_top3"],
            data["keywords_top10"],
            data["keywords_top20"],
            data["total_keywords"],
        )
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

    # ── Bottom Row: Top Keywords + Competitors ─────────────────────────────────
    kw_col, comp_col = st.columns([2, 1])

    with kw_col:
        section_header("Top Performing Keywords")
        df = pd.DataFrame(data["top_keywords"])

        def format_change(val):
            if val > 0:
                return f"⬆️ +{val}"
            elif val < 0:
                return f"⬇️ {val}"
            return "— Stable"

        def format_pos(pos):
            if pos <= 3: return f"🥇 #{pos}"
            if pos <= 10: return f"🔵 #{pos}"
            return f"#{pos}"

        display_df = pd.DataFrame({
            "Keyword": df["keyword"],
            "Position": df["position"].apply(format_pos),
            "Change": df["change"].apply(format_change),
            "Search Volume": df["volume"].apply(lambda v: f"{v:,}"),
        })
        st.dataframe(display_df, use_container_width=True, hide_index=True)

    with comp_col:
        section_header("Competitor Comparison")
        fig3 = competitor_comparison_chart(data["competitors"])
        st.plotly_chart(fig3, use_container_width=True, config={"displayModeBar": False})

    # ── Disclaimer ─────────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    estimate_banner(
        "⚠️ Visibility Score is a calculated estimate using observed SERP positions × CTR model. "
        "It is NOT an official Google metric and does not represent actual traffic or clicks."
    )
