"""SERP Explorer page — inspect raw SERP results for any keyword."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import asyncio
import pandas as pd
from components.ui import page_header, section_header, empty_state, info_banner


def render():
    page_header("SERP Explorer", "Inspect real Google search results for any keyword")

    col1, col2, col3, col4, col5 = st.columns([3, 2, 2, 2, 1])
    with col1:
        keyword = st.text_input("Keyword", placeholder="e.g. plumber services delhi")
    with col2:
        country = st.selectbox("Country", ["India", "United States", "United Kingdom"])
    with col3:
        language = st.selectbox("Language", ["English", "Hindi", "Spanish"])
    with col4:
        device = st.selectbox("Device", ["Desktop", "Mobile"])
    with col5:
        st.markdown("<br>", unsafe_allow_html=True)
        search_btn = st.button("🔍 Search", type="primary")

    if search_btn and keyword.strip():
        from services.serp.provider_factory import get_serp_provider

        provider = get_serp_provider()
        provider_name = provider.get_provider_name()

        with st.spinner(f"Fetching SERP via {provider_name}…"):
            async def _fetch():
                return await provider.search(keyword.strip(), country, language.split()[0].lower(), device.lower())
            response = asyncio.run(_fetch())

        if not response.success:
            st.error(f"SERP fetch failed: {response.error_message}")
            return

        st.success(f"✅ Retrieved {len(response.organic_results)} organic results via **{provider_name}**")
        info_banner(f"Provider: {provider_name} · Fetched: {response.fetched_at.strftime('%Y-%m-%d %H:%M UTC')}")

        section_header("Organic Results")
        rows = []
        for r in response.organic_results:
            rows.append({
                "#": r.position,
                "Domain": r.domain,
                "Title": r.title[:70] + "…" if r.title and len(r.title) > 70 else r.title or "—",
                "URL": r.url[:80] + "…" if len(r.url) > 80 else r.url,
                "Description": (r.description or "")[:100] + "…" if r.description and len(r.description) > 100 else r.description or "—",
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        if response.paid_results:
            section_header("Paid (Ad) Results")
            paid_rows = [{"#": r.position, "Domain": r.domain, "Title": r.title, "URL": r.url} for r in response.paid_results]
            st.dataframe(pd.DataFrame(paid_rows), use_container_width=True, hide_index=True)
    else:
        empty_state("📋", "Enter a keyword to explore", "Search any keyword to see the real Google SERP results.")
