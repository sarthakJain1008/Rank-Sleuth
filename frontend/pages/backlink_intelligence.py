import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import streamlit as st
from components.ui import page_header, empty_state

def render():
    page_header("Backlink Intelligence", "Analyze backlinks from licensed data providers")
    empty_state("🔗", "Coming in Phase 4", "Backlink discovery requires a licensed data provider (DataForSEO Backlinks or Majestic). Configure in Settings.")
