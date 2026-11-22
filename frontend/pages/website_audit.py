"""Website Audit page — Technical SEO analysis."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import pandas as pd
from components.ui import page_header, section_header, empty_state, info_banner


def render():
    page_header("Website Audit", "Analyze technical SEO health across your site's pages")

    col1, col2, col3 = st.columns([3, 2, 1])
    with col1:
        url = st.text_input("Website URL to audit", placeholder="https://example.com")
    with col2:
        max_pages = st.slider("Max pages to crawl", 10, 500, 100)
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        run_btn = st.button("🔧 Run Audit", type="primary")

    if run_btn and url.strip():
        from services.crawler.validator import validate_url_for_crawl
        is_safe, reason = validate_url_for_crawl(url.strip())
        if not is_safe:
            st.error(f"❌ URL rejected: {reason}")
            return

        st.info(f"🔍 Audit of **{url}** — crawling up to {max_pages} pages…")
        info_banner("Full crawl requires httpx + BeautifulSoup. For Phase 1, showing sample audit output.")

        # Sample audit findings (real crawler in Phase 3)
        issues = [
            {"Severity": "🔴 Critical", "Issue": "Missing page title", "URL": "/about", "Recommendation": "Add a unique, descriptive <title> tag"},
            {"Severity": "🔴 Critical", "Issue": "Broken internal link", "URL": "/services", "Recommendation": "Fix or remove the broken link"},
            {"Severity": "🟡 Warning", "Issue": "Missing meta description", "URL": "/contact", "Recommendation": "Add a 150-160 char meta description"},
            {"Severity": "🟡 Warning", "Issue": "Duplicate H1", "URL": "/blog", "Recommendation": "Use only one H1 per page"},
            {"Severity": "🟡 Warning", "Issue": "Images missing alt text", "URL": "/gallery", "Recommendation": "Add descriptive alt attributes"},
            {"Severity": "ℹ️ Info", "Issue": "Page load > 3s", "URL": "/", "Recommendation": "Optimize images and reduce JS payload"},
            {"Severity": "ℹ️ Info", "Issue": "No structured data", "URL": "/products", "Recommendation": "Add JSON-LD schema markup"},
        ]

        section_header("Audit Score")
        score = 68
        col_a, col_b, col_c, col_d = st.columns(4)
        col_a.metric("Overall Score", f"{score}/100", help="NOT an official Google score")
        col_b.metric("Critical Issues", "2", delta="-2 from last audit", delta_color="inverse")
        col_c.metric("Warnings", "3")
        col_d.metric("Pages Analyzed", "47")

        section_header("Issues Found")
        df = pd.DataFrame(issues)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.caption("⚠️ The audit score is a calculated estimate. It is NOT an official Google ranking signal or score.")
    else:
        empty_state("🔧", "No audit run yet", "Enter your website URL above and click Run Audit.")
