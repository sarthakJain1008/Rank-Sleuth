"""
Shared UI components for RankScope Streamlit dashboard.
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Optional, List, Dict, Any


EMERALD = "#10b981"
EMERALD_DARK = "#059669"
NAVY = "#0f172a"
SLATE = "#64748b"
LIGHT_BG = "#f8fafc"


def metric_card(
    label: str,
    value: str,
    delta: Optional[str] = None,
    delta_type: str = "neutral",  # "up", "down", "neutral"
    icon: str = "",
    help_text: Optional[str] = None,
):
    """Renders a styled metric card."""
    delta_class = {"up": "delta-up", "down": "delta-down", "neutral": "delta-neutral"}.get(delta_type, "delta-neutral")
    delta_arrow = {"up": "↑", "down": "↓", "neutral": "·"}.get(delta_type, "·")
    delta_html = f'<div class="metric-delta {delta_class}">{delta_arrow} {delta}</div>' if delta else ""
    help_html = f'<div style="font-size:11px;color:#94a3b8;margin-top:4px">{help_text}</div>' if help_text else ""
    icon_html = f'<span style="font-size:18px;margin-bottom:4px;display:block">{icon}</span>' if icon else ""
    st.markdown(
        f"""
        <div class="metric-card">
            {icon_html}
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            {delta_html}
            {help_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def visibility_score_card(score: float, total_keywords: int, disclaimer: bool = True):
    """Renders the SEO Visibility Score hero card."""
    disclaimer_html = (
        '<div class="score-disclaimer">Calculated estimate · Not an official Google metric</div>'
        if disclaimer else ""
    )
    st.markdown(
        f"""
        <div class="visibility-score-card">
            <div class="score-label">SEO Visibility Score</div>
            <div class="score-value">{score:.1f}<span class="score-suffix">/100</span></div>
            <div style="color:#94a3b8;font-size:12px;margin-top:6px">
                Based on {total_keywords:,} tracked keywords
            </div>
            {disclaimer_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def empty_state(icon: str, title: str, description: str, action_label: Optional[str] = None):
    """Renders a centered empty state."""
    st.markdown(
        f"""
        <div class="empty-state">
            <div class="empty-state-icon">{icon}</div>
            <div class="empty-state-title">{title}</div>
            <div class="empty-state-desc">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_header(title: str):
    """Renders a styled section header with emerald underline."""
    st.markdown(f'<div class="section-header">{title}</div>', unsafe_allow_html=True)


def estimate_banner(text: str = "⚠️ Traffic values are estimates based on position × CTR model. Not actual visitor data."):
    """Shows the estimate disclaimer banner."""
    st.markdown(f'<div class="estimate-banner">{text}</div>', unsafe_allow_html=True)


def info_banner(text: str):
    """Shows an info banner."""
    st.markdown(f'<div class="info-banner">ℹ️ {text}</div>', unsafe_allow_html=True)


def page_header(title: str, subtitle: str = ""):
    """Renders the page title and subtitle."""
    sub = f'<p class="page-subtitle">{subtitle}</p>' if subtitle else ""
    st.markdown(
        f"""
        <div class="page-header">
            <div>
                <h1 class="page-title">{title}</h1>
                {sub}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def position_badge(pos: Optional[int]) -> str:
    """Returns HTML badge for a ranking position."""
    if pos is None:
        return '<span class="badge badge-neutral">Not ranked</span>'
    if pos <= 3:
        return f'<span class="badge badge-success">#{pos}</span>'
    if pos <= 10:
        return f'<span class="badge badge-info">#{pos}</span>'
    if pos <= 20:
        return f'<span class="badge badge-warning">#{pos}</span>'
    return f'<span class="badge badge-neutral">#{pos}</span>'


def ranking_trend_chart(dates: List, positions: List, keyword: str = "") -> go.Figure:
    """Creates a Plotly line chart for ranking trend (inverted Y axis — lower position = better)."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, y=positions,
        mode="lines+markers",
        name="Position",
        line=dict(color=EMERALD, width=2.5),
        marker=dict(size=6, color=EMERALD),
        hovertemplate="<b>%{x}</b><br>Position: #%{y}<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text=f"Ranking Trend — {keyword}" if keyword else "Ranking Trend", font_size=13),
        yaxis=dict(
            autorange="reversed",
            title="Ranking Position",
            gridcolor="#f1f5f9",
            tickformat="d",
        ),
        xaxis=dict(gridcolor="#f1f5f9"),
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=280,
        margin=dict(l=40, r=20, t=40, b=20),
        font=dict(family="Inter", size=11),
        showlegend=False,
    )
    return fig


def visibility_trend_chart(dates: List, scores: List) -> go.Figure:
    """Creates an area chart for visibility score over time."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, y=scores,
        mode="lines",
        fill="tozeroy",
        fillcolor="rgba(16, 185, 129, 0.1)",
        line=dict(color=EMERALD, width=2.5),
        hovertemplate="<b>%{x}</b><br>Score: %{y:.1f}<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text="SEO Visibility Trend", font_size=13),
        yaxis=dict(range=[0, 100], title="Visibility Score", gridcolor="#f1f5f9"),
        xaxis=dict(gridcolor="#f1f5f9"),
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=240,
        margin=dict(l=40, r=20, t=40, b=20),
        font=dict(family="Inter", size=11),
    )
    return fig


def keyword_distribution_chart(top3: int, top10: int, top20: int, total: int) -> go.Figure:
    """Creates a horizontal bar chart for keyword distribution."""
    not_top20 = max(0, total - top20)
    fig = go.Figure(go.Bar(
        x=[top3, top10 - top3, top20 - top10, not_top20],
        y=["Top 3", "4–10", "11–20", "21+"],
        orientation="h",
        marker_color=[EMERALD, "#3b82f6", "#f59e0b", "#e2e8f0"],
        text=[f"{v:,}" for v in [top3, top10 - top3, top20 - top10, not_top20]],
        textposition="auto",
        hovertemplate="%{y}: %{x} keywords<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text="Keyword Distribution by Position", font_size=13),
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=220,
        margin=dict(l=20, r=20, t=40, b=20),
        font=dict(family="Inter", size=11),
        xaxis=dict(gridcolor="#f1f5f9"),
        yaxis=dict(gridcolor="#f1f5f9"),
    )
    return fig


def competitor_comparison_chart(competitors: List[Dict]) -> go.Figure:
    """Bar chart comparing visibility scores across competitors."""
    if not competitors:
        return go.Figure()
    domains = [c.get("domain", "") for c in competitors]
    scores = [c.get("score", 0) for c in competitors]
    colors = [EMERALD if c.get("is_target") else "#94a3b8" for c in competitors]
    fig = go.Figure(go.Bar(
        x=domains, y=scores,
        marker_color=colors,
        text=[f"{s:.1f}" for s in scores],
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>Visibility: %{y:.1f}<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text="Competitor Visibility Comparison", font_size=13),
        plot_bgcolor="white",
        paper_bgcolor="white",
        yaxis=dict(range=[0, 105], title="Visibility Score", gridcolor="#f1f5f9"),
        height=260,
        margin=dict(l=20, r=20, t=40, b=40),
        font=dict(family="Inter", size=11),
    )
    return fig
