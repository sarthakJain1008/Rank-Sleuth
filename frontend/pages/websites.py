"""
Websites page — Add and manage tracked websites.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
from components.ui import page_header, section_header, empty_state, info_banner


def render():
    page_header(
        "Websites",
        "Add and manage the websites you want to track",
    )

    # ── Add Website Form ───────────────────────────────────────────────────────
    with st.expander("➕ Add New Website", expanded=True):
        with st.form("add_website_form"):
            col1, col2 = st.columns(2)
            with col1:
                url = st.text_input("Website URL *", placeholder="https://example.com")
                business_name = st.text_input("Business Name *", placeholder="Acme Corp")
                industry = st.selectbox(
                    "Industry",
                    ["E-commerce", "SaaS / Technology", "Local Services", "Healthcare",
                     "Finance", "Education", "Real Estate", "Travel", "Media / Blog", "Other"],
                )
            with col2:
                country = st.selectbox(
                    "Target Country *",
                    ["India", "United States", "United Kingdom", "Canada", "Australia",
                     "Germany", "France", "Singapore", "UAE", "Other"],
                )
                city = st.text_input("Target City (optional)", placeholder="Delhi, Mumbai...")
                language = st.selectbox("Language", ["English", "Hindi", "Spanish", "French", "German", "Other"])

            competitors_raw = st.text_area(
                "Competitor Domains (one per line)",
                placeholder="competitor1.com\ncompetitor2.com",
                height=80,
            )

            submit = st.form_submit_button("Add Website", type="primary")

        if submit:
            if not url or not business_name:
                st.error("Please fill in URL and Business Name.")
            else:
                # Clean domain
                domain = url.strip().lower().lstrip("https://").lstrip("http://").rstrip("/").split("/")[0]
                competitors = [c.strip() for c in competitors_raw.splitlines() if c.strip()]

                # Store in session (will persist to DB when PostgreSQL is connected)
                if "websites" not in st.session_state:
                    st.session_state["websites"] = []

                entry = {
                    "domain": domain,
                    "url": url.strip(),
                    "business_name": business_name,
                    "industry": industry,
                    "country": country,
                    "city": city,
                    "language": language,
                    "competitors": competitors,
                    "added": "just now",
                }
                st.session_state["websites"].append(entry)
                st.success(f"✅ **{domain}** added successfully! Set up keyword tracking to begin monitoring.")

    # ── Existing websites ──────────────────────────────────────────────────────
    section_header("Your Websites")

    websites = st.session_state.get("websites", [])

    if not websites:
        empty_state(
            "🌐",
            "No websites added yet",
            "Add your first website above to start tracking SEO performance.",
        )
        return

    for site in websites:
        with st.container():
            c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
            with c1:
                st.markdown(f"**🌐 {site['domain']}**  \n{site['business_name']}")
            with c2:
                st.markdown(f"📍 {site['country']}" + (f" · {site['city']}" if site.get('city') else ""))
            with c3:
                comps = site.get("competitors", [])
                st.markdown(f"⚔️ {len(comps)} competitor(s)" if comps else "No competitors added")
            with c4:
                if st.button("View", key=f"view_{site['domain']}"):
                    st.session_state["active_website"] = site["domain"]
            st.markdown("---")

    info_banner(
        "Database persistence is enabled when PostgreSQL is running. "
        "Currently storing in session. Run `docker compose up postgres` to enable persistent storage."
    )
