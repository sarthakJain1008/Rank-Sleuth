import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import streamlit as st
from components.ui import page_header, empty_state

def render():
    page_header("SEO Reports", "Generate and export SEO performance reports")
    empty_state("📄", "Coming in Phase 7", "PDF/CSV export, scheduled reports, and historical comparison reports.")
