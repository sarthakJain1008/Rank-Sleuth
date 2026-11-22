import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import streamlit as st
from components.ui import page_header, empty_state

def render():
    page_header("Content Intelligence", "Analyze content gaps and keyword-to-page relevance")
    empty_state("📝", "Coming in Phase 3", "Content opportunity analysis, keyword-to-page mapping, and intent mismatch detection.")
