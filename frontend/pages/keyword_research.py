"""Stub pages for sections not yet built."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import streamlit as st
from components.ui import page_header, empty_state

def render():
    page_header("Keyword Research", "Discover keyword opportunities, volume, difficulty and CPC")
    empty_state("🔍", "Coming in Phase 3", "Keyword research with search volume, difficulty, CPC and intent classification.")
