"""
Keyword Tracker page.
Allows users to add keywords, trigger SERP checks, and view ranking history.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import asyncio
import pandas as pd
from datetime import datetime, timezone
from components.ui import page_header, section_header, empty_state, estimate_banner, ranking_trend_chart


def _run_serp_check(keyword: str, domain: str, country: str, device: str) -> dict:
    """Runs a SERP check using the configured provider (mock in dev)."""
    from services.serp.provider_factory import get_serp_provider
    from services.ranking.calculator import find_domain_ranking
    from services.traffic.estimator import estimate_monthly_traffic

    provider = get_serp_provider()

    async def _check():
        return await provider.search(
            keyword=keyword,
            country=country,
            language="en",
            device=device.lower(),
            num_results=100,
        )

    response = asyncio.run(_check())
    ranking = find_domain_ranking(response, domain)

    traffic = None
    if ranking["found"] and ranking["best_position"]:
        traffic = estimate_monthly_traffic(5000, ranking["best_position"], device.lower())

    return {
        "keyword": keyword,
        "domain": domain,
        "serp_response": response,
        "ranking": ranking,
        "traffic_estimate": traffic,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


def render():
    page_header(
        "Keyword Tracker",
        "Track Google ranking positions for your keywords",
    )

    # ── Add keyword form ───────────────────────────────────────────────────────
    with st.expander("➕ Add Keywords to Track", expanded=True):
        with st.form("add_keyword_form"):
            col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
            with col1:
                keyword_input = st.text_area(
                    "Keywords (one per line)",
                    placeholder="e.g.\nelectrician services india\nplumber near me\nhome repair services",
                    height=100,
                )
            with col2:
                domain_input = st.text_input(
                    "Target domain",
                    placeholder="e.g. urbancompany.com",
                    value=st.session_state.get("tracked_domain", ""),
                )
            with col3:
                country_input = st.selectbox(
                    "Country",
                    ["India", "United States", "United Kingdom", "Canada", "Australia"],
                    key="kw_country",
                )
            with col4:
                device_input = st.selectbox("Device", ["Desktop", "Mobile"], key="kw_device")

            submitted = st.form_submit_button("🔍 Check Rankings Now", type="primary")

    if submitted and keyword_input.strip() and domain_input.strip():
        keywords = [k.strip() for k in keyword_input.strip().splitlines() if k.strip()]

        if not keywords:
            st.warning("Please enter at least one keyword.")
            return

        # Domain strip
        domain = domain_input.strip().lower().lstrip("https://").lstrip("http://").rstrip("/").split("/")[0]
        st.session_state["tracked_domain"] = domain

        results = []
        progress = st.progress(0, text=f"Checking {len(keywords)} keyword(s)...")

        for i, kw in enumerate(keywords):
            try:
                result = _run_serp_check(kw, domain, country_input, device_input)
                results.append(result)
            except Exception as e:
                results.append({
                    "keyword": kw, "domain": domain,
                    "ranking": {"found": False, "best_position": None},
                    "error": str(e),
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                })
            progress.progress((i + 1) / len(keywords), text=f"Checked: {kw}")

        progress.empty()
        st.session_state["last_serp_results"] = results
        st.success(f"✅ Checked {len(keywords)} keyword(s) for **{domain}**")

    # ── Results display ────────────────────────────────────────────────────────
    if "last_serp_results" in st.session_state:
        results = st.session_state["last_serp_results"]
        section_header("Ranking Results")

        # Build results dataframe
        rows = []
        for r in results:
            ranking = r.get("ranking", {})
            pos = ranking.get("best_position")
            found = ranking.get("found", False)
            change_str = "New" if found else "—"

            pos_display = f"#{pos}" if pos else "Not found"
            if pos and pos <= 3:
                pos_display = f"🥇 #{pos}"
            elif pos and pos <= 10:
                pos_display = f"🔵 #{pos}"

            traffic_est = None
            if r.get("traffic_estimate"):
                traffic_est = f"~{r['traffic_estimate']['estimated_monthly_clicks']:,} (est.)"

            rows.append({
                "Keyword": r["keyword"],
                "Position": pos_display,
                "Ranking URL": ranking.get("ranking_urls", [{}])[0].get("url", "—") if found else "—",
                "Est. Monthly Traffic": traffic_est or "—",
                "Depth Checked": ranking.get("result_depth_checked", "—"),
                "Provider": r.get("serp_response").provider if hasattr(r.get("serp_response"), "provider") else "mock",
                "Checked": r["checked_at"][:16].replace("T", " "),
            })

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Detailed view
        section_header("Detailed SERP View")
        kw_select = st.selectbox("View SERP details for:", [r["keyword"] for r in results])
        selected = next((r for r in results if r["keyword"] == kw_select), None)

        if selected:
            sr = selected.get("serp_response")
            if sr and hasattr(sr, "organic_results") and sr.organic_results:
                tabs = st.tabs(["Organic Results", "Ranking Details"])

                with tabs[0]:
                    serp_rows = []
                    for item in sr.organic_results[:20]:
                        is_target = item.domain.lower().lstrip("www.") == selected["domain"].lstrip("www.")
                        serp_rows.append({
                            "#": item.position,
                            "Domain": f"**{item.domain}**" if is_target else item.domain,
                            "Title": item.title[:60] + "…" if len(item.title) > 60 else item.title,
                            "URL": item.url[:70] + "…" if len(item.url) > 70 else item.url,
                        })
                    serp_df = pd.DataFrame(serp_rows)
                    st.dataframe(serp_df, use_container_width=True, hide_index=True)

                with tabs[1]:
                    rk = selected["ranking"]
                    if rk["found"]:
                        st.success(f"✅ **{selected['domain']}** found at position **#{rk['best_position']}**")
                        for url_info in rk["ranking_urls"]:
                            st.write(f"- **#{url_info['position']}** · {url_info['url']}")
                        if rk.get("is_subdomain_match"):
                            st.info("ℹ️ Matched via subdomain.")
                    else:
                        depth = rk.get("result_depth_checked", "unknown")
                        st.warning(
                            f"⚠️ **{selected['domain']}** was not found in the top {depth} results checked. "
                            "This does not mean the domain has no ranking — it may appear beyond the checked depth."
                        )

        estimate_banner()

    else:
        section_header("Tracked Keywords")
        empty_state(
            "🔑",
            "No keywords tracked yet",
            "Add keywords above and click 'Check Rankings Now' to start tracking.",
        )
