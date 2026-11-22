"""
Frontend API client — talks to the FastAPI backend.
All calls are synchronous httpx calls (Streamlit is sync).
"""
import os
import httpx
import streamlit as st
from typing import Optional, Dict, Any, List

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")
_TIMEOUT = 15.0


def _headers() -> Dict[str, str]:
    """Return Authorization header if token is in session state."""
    token = st.session_state.get("auth_token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def _get(path: str, params: Optional[Dict] = None) -> Optional[Dict[str, Any]]:
    try:
        resp = httpx.get(f"{API_BASE}{path}", headers=_headers(), params=params, timeout=_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPStatusError as e:
        st.error(f"API error {e.response.status_code}: {e.response.text}")
        return None
    except httpx.RequestError as e:
        st.warning(f"Cannot reach backend ({API_BASE}). Running in offline mode.")
        return None


def _post(path: str, json: Dict) -> Optional[Dict[str, Any]]:
    try:
        resp = httpx.post(f"{API_BASE}{path}", headers=_headers(), json=json, timeout=_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPStatusError as e:
        st.error(f"API error {e.response.status_code}: {e.response.text}")
        return None
    except httpx.RequestError:
        st.warning(f"Cannot reach backend ({API_BASE}). Running in offline mode.")
        return None


def _delete(path: str) -> bool:
    try:
        resp = httpx.delete(f"{API_BASE}{path}", headers=_headers(), timeout=_TIMEOUT)
        return resp.status_code in (200, 204)
    except httpx.RequestError:
        return False


# ── Auth ──────────────────────────────────────────────────────────────────────

def login(email: str, password: str) -> Optional[str]:
    """Login and return JWT token, or None on failure."""
    result = _post("/auth/login", {"email": email, "password": password})
    return result.get("access_token") if result else None


def register(full_name: str, email: str, password: str) -> Optional[Dict]:
    return _post("/auth/register", {"full_name": full_name, "email": email, "password": password})


def get_me() -> Optional[Dict]:
    return _get("/auth/me")


# ── Projects ─────────────────────────────────────────────────────────────────

def list_projects() -> List[Dict]:
    return _get("/projects") or []


def create_project(name: str, description: str = "") -> Optional[Dict]:
    return _post("/projects", {"name": name, "description": description})


def get_project(project_id: str) -> Optional[Dict]:
    return _get(f"/projects/{project_id}")


# ── Domains ───────────────────────────────────────────────────────────────────

def list_domains(project_id: str) -> List[Dict]:
    return _get(f"/projects/{project_id}/domains") or []


def add_domain(
    project_id: str,
    domain: str,
    display_name: str = "",
    is_target: bool = True,
    country: str = "IN",
    language: str = "en",
) -> Optional[Dict]:
    return _post(
        f"/projects/{project_id}/domains",
        {
            "domain": domain,
            "display_name": display_name or domain,
            "is_target": is_target,
            "country": country,
            "language": language,
        },
    )


# ── Rankings ──────────────────────────────────────────────────────────────────

def get_current_positions(domain_id: str) -> List[Dict]:
    return _get(f"/domains/{domain_id}/rankings/current") or []


def get_ranking_history(
    domain_id: str, keyword_id: Optional[str] = None, limit: int = 100
) -> List[Dict]:
    params = {"limit": limit}
    if keyword_id:
        params["keyword_id"] = keyword_id
    return _get(f"/domains/{domain_id}/rankings/history", params=params) or []


# ── Competitors ───────────────────────────────────────────────────────────────

def list_competitors(project_id: str) -> List[Dict]:
    return _get(f"/projects/{project_id}/competitors") or []


def add_competitor(project_id: str, domain: str, display_name: str = "") -> Optional[Dict]:
    return _post(
        f"/projects/{project_id}/competitors",
        {"domain": domain, "display_name": display_name or domain},
    )


def get_keyword_gap(
    project_id: str, target_domain_id: str, competitor_domain: str
) -> Optional[Dict]:
    return _get(
        f"/projects/{project_id}/competitors/keyword-gap",
        params={"target_domain_id": target_domain_id, "competitor_domain": competitor_domain},
    )


# ── Audits ────────────────────────────────────────────────────────────────────

def run_audit(domain_id: str, max_pages: int = 50, include_pagespeed: bool = True) -> Optional[Dict]:
    return _post(
        "/audits",
        {"domain_id": domain_id, "max_pages": max_pages, "include_pagespeed": include_pagespeed},
    )


def list_audits(domain_id: str) -> List[Dict]:
    return _get(f"/audits/domain/{domain_id}") or []


def get_audit(audit_id: str) -> Optional[Dict]:
    return _get(f"/audits/{audit_id}")


# ── Reports ───────────────────────────────────────────────────────────────────

def get_domain_report(domain_id: str) -> Optional[Dict]:
    """
    Returns aggregated SEO report.
    Traffic and visibility data are estimates — not sourced from Google Analytics or Search Console.
    """
    return _get(f"/reports/domain/{domain_id}")


# ── Sites (legacy) ────────────────────────────────────────────────────────────

def list_sites() -> List[Dict]:
    return _get("/sites") or []


def create_site(domain: str, display_name: str = "") -> Optional[Dict]:
    return _post("/sites", {"domain": domain, "display_name": display_name or domain})


# ── Backend health ────────────────────────────────────────────────────────────

def backend_online() -> bool:
    """Check if the FastAPI backend is reachable."""
    try:
        resp = httpx.get(f"{API_BASE}/", timeout=3.0)
        return resp.status_code == 200
    except Exception:
        return False
