import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import streamlit as st
from components.ui import page_header, empty_state

def render():
    page_header("ML Insights", "AI-powered SEO recommendations and predictions")
    st.info("🤖 ML models require sufficient historical ranking data (60+ days). The following models will be available:")
    models = [
        ("Search Intent Classification", "Classifies keywords as Informational / Commercial / Transactional / Navigational", "Phase 3"),
        ("Keyword Clustering", "Groups related keywords into topics using Sentence Transformers + K-Means / HDBSCAN", "Phase 3"),
        ("Ranking Opportunity Predictor", "Scores keyword opportunities using Random Forest / XGBoost", "Phase 5"),
        ("Ranking Trend Forecasting", "ARIMA / Prophet / XGBoost lag-feature models", "Phase 5 — requires 60+ days data"),
    ]
    for name, desc, phase in models:
        with st.expander(f"🤖 {name} · {phase}"):
            st.write(desc)
            st.caption("Status: Not yet trained — build Phase 1 data first.")
