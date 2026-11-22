"""Competitor Intelligence page."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import asyncio
import pandas as pd
from components.ui import page_header, section_header, empty_state, estimate_banner, info_banner


def render():
    page_header("Competitor Intelligence", "Compare keyword rankings and find gaps vs competitors")

    col1, col2 = st.columns([2, 2])
    with col1:
        target = st.text_input("Your Domain", placeholder="yoursite.com", key="comp_target")
    with col2:
        comp_raw = st.text_area("Competitor Domains (one per line)", placeholder="competitor1.com\ncompetitor2.com", height=70, key="comp_domains")

    keywords_raw = st.text_area("Keywords to compare (one per line)", placeholder="plumber services\nhome repair delhi", height=80, key="comp_keywords")
    country = st.selectbox("Country", ["India", "United States", "United Kingdom"], key="comp_country")

    if st.button("⚔️ Run Comparison", type="primary"):
        if not target or not keywords_raw:
            st.warning("Please enter your domain and at least one keyword.")
            return

        domains = [target.strip()] + [d.strip() for d in comp_raw.splitlines() if d.strip()]
        keywords = [k.strip() for k in keywords_raw.splitlines() if k.strip()]

        from services.serp.provider_factory import get_serp_provider
        from services.ranking.calculator import find_domain_ranking

        provider = get_serp_provider()
        results = {}  # domain → {keyword → position}

        for domain in domains:
            results[domain] = {}

        progress = st.progress(0, f"Checking {len(keywords)} keywords…")
        for i, kw in enumerate(keywords):
            async def _check():
                return await provider.search(kw, country, "en", "desktop")
            resp = asyncio.run(_check())

            for domain in domains:
                rk = find_domain_ranking(resp, domain)
                results[domain][kw] = rk.get("best_position")
            progress.progress((i+1)/len(keywords), f"Checked: {kw}")
        progress.empty()

        section_header("Comparison Table")
        rows = []
        for kw in keywords:
            row = {"Keyword": kw}
            for domain in domains:
                pos = results[domain][kw]
                row[domain] = f"#{pos}" if pos else "Not found"
            rows.append(row)
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        section_header("Keyword Gap — Competitors rank, you don't")
        gaps = []
        for kw in keywords:
            your_pos = results[target][kw]
            comp_positions = {d: results[d][kw] for d in domains if d != target}
            comp_ranked = {d: p for d, p in comp_positions.items() if p is not None}
            if your_pos is None and comp_ranked:
                best_comp = min(comp_ranked, key=comp_ranked.get)
                gaps.append({"Keyword": kw, "Your Position": "Not found", "Best Competitor": best_comp, "Their Position": f"#{comp_ranked[best_comp]}"})
        if gaps:
            st.dataframe(pd.DataFrame(gaps), use_container_width=True, hide_index=True)
        else:
            st.success("No keyword gaps found in this keyword set.")

        estimate_banner("⚠️ Competitor positions are SERP observations, not access to their analytics.")
    else:
        empty_state("⚔️", "No comparison run yet", "Enter your domain, competitors, and keywords above.")
