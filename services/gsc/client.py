"""
Google Search Console OAuth and API client.

Pattern adapted from ViniciusStanula/Search-Console-API (open-source).
Upgraded with:
  - FastAPI-compatible async wrapper
  - Batched pagination (25k rows/call → up to 500k rows)
  - Structured DataFrame output
  - Full 16-month historical range
"""

import os
from pathlib import Path
from typing import List, Optional
import pandas as pd


# ---------------------------------------------------------------------------
# OAuth helpers
# ---------------------------------------------------------------------------

def get_gsc_service(credentials_json_path: Optional[str] = None):
    """
    Build and return an authenticated Google Search Console API service object.

    Requires a credentials.json (OAuth2 client secret) file obtained from:
    https://console.cloud.google.com/ → APIs & Services → Credentials

    Args:
        credentials_json_path: Path to credentials.json. Falls back to
                               GSC_CREDENTIALS_PATH env var or ./credentials.json

    Returns:
        googleapiclient.discovery.Resource  (the GSC service object)
    """
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    import pickle

    SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]
    cred_path = (
        credentials_json_path
        or os.environ.get("GSC_CREDENTIALS_PATH", "credentials.json")
    )
    token_path = "token.pickle"
    creds = None

    if Path(token_path).exists():
        with open(token_path, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(cred_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "wb") as f:
            pickle.dump(creds, f)

    return build("searchconsole", "v1", credentials=creds)


def get_gsc_service_from_token_dict(token: dict):
    """
    Build GSC service from a token dictionary (Streamlit secrets.toml compatible).
    """
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(
        token=token.get("token"),
        refresh_token=token.get("refresh_token"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=token.get("client_id"),
        client_secret=token.get("client_secret"),
        scopes=["https://www.googleapis.com/auth/webmasters.readonly"],
    )
    return build("searchconsole", "v1", credentials=creds)


# ---------------------------------------------------------------------------
# Core fetcher — batched pagination (key contribution from ViniciusStanula)
# ---------------------------------------------------------------------------

def fetch_search_analytics_batched(
    service,
    site_url: str,
    start_date: str,
    end_date: str,
    dimensions: List[str],
    row_limit: int = 25_000,
    max_rows: int = 500_000,
    filters: Optional[List[dict]] = None,
) -> pd.DataFrame:
    """
    Fetch up to max_rows from GSC Search Analytics API using offset pagination.

    Bypasses the 1,000-row GSC UI restriction. Fetches in chunks of `row_limit`
    rows using the `startRow` parameter until the API returns fewer rows than
    requested (indicating exhaustion) or max_rows is reached.

    Args:
        service:     Authenticated GSC service from get_gsc_service().
        site_url:    Property URL as registered in Search Console, e.g.
                     "https://example.com/" or "sc-domain:example.com"
        start_date:  "YYYY-MM-DD" — up to 16 months back
        end_date:    "YYYY-MM-DD"
        dimensions:  e.g. ["query"], ["page"], ["query", "page"], ["date", "query"]
        row_limit:   Rows per API call (max 25,000)
        max_rows:    Hard ceiling on total rows returned
        filters:     Optional GSC dimension filter objects

    Returns:
        pd.DataFrame with columns matching dimensions + clicks, impressions, ctr, position
    """
    all_rows: list = []
    start_row = 0

    request_body: dict = {
        "startDate": start_date,
        "endDate": end_date,
        "dimensions": dimensions,
        "rowLimit": row_limit,
        "startRow": start_row,
    }
    if filters:
        request_body["dimensionFilterGroups"] = [{"filters": filters}]

    while len(all_rows) < max_rows:
        request_body["startRow"] = start_row
        response = (
            service.searchanalytics()
            .query(siteUrl=site_url, body=request_body)
            .execute()
        )
        rows = response.get("rows", [])
        if not rows:
            break
        all_rows.extend(rows)
        start_row += len(rows)
        if len(rows) < row_limit:
            break

    return _rows_to_dataframe(all_rows, dimensions)


def _rows_to_dataframe(rows: list, dimensions: List[str]) -> pd.DataFrame:
    """Convert raw GSC API rows list to a tidy DataFrame."""
    records = []
    for row in rows:
        record = dict(zip(dimensions, row.get("keys", [])))
        record["clicks"] = int(row.get("clicks", 0))
        record["impressions"] = int(row.get("impressions", 0))
        record["ctr"] = round(float(row.get("ctr", 0.0)) * 100, 2)   # as %
        record["position"] = round(float(row.get("position", 0.0)), 1)
        records.append(record)
    if not records:
        cols = dimensions + ["clicks", "impressions", "ctr", "position"]
        return pd.DataFrame(columns=cols)
    return pd.DataFrame(records)


# ---------------------------------------------------------------------------
# Convenience fetchers
# ---------------------------------------------------------------------------

def fetch_top_queries(service, site_url: str,
                      start_date: str, end_date: str,
                      max_rows: int = 50_000) -> pd.DataFrame:
    """Return all tracked queries with clicks/impressions/ctr/position."""
    return fetch_search_analytics_batched(
        service, site_url, start_date, end_date,
        dimensions=["query"], max_rows=max_rows
    )


def fetch_top_pages(service, site_url: str,
                    start_date: str, end_date: str,
                    max_rows: int = 50_000) -> pd.DataFrame:
    """Return all pages with performance data."""
    return fetch_search_analytics_batched(
        service, site_url, start_date, end_date,
        dimensions=["page"], max_rows=max_rows
    )


def fetch_query_page_pairs(service, site_url: str,
                            start_date: str, end_date: str,
                            max_rows: int = 100_000) -> pd.DataFrame:
    """Return query×page combinations — identifies which page ranks for each keyword."""
    return fetch_search_analytics_batched(
        service, site_url, start_date, end_date,
        dimensions=["query", "page"], max_rows=max_rows
    )


def fetch_daily_performance(service, site_url: str,
                             start_date: str, end_date: str) -> pd.DataFrame:
    """Return daily aggregated clicks/impressions/CTR/position trend."""
    return fetch_search_analytics_batched(
        service, site_url, start_date, end_date,
        dimensions=["date"]
    )


def fetch_striking_distance_keywords(
    service, site_url: str,
    start_date: str, end_date: str,
    position_min: float = 8.0,
    position_max: float = 20.0,
    min_impressions: int = 50,
) -> pd.DataFrame:
    """
    Return keywords ranked between `position_min` and `position_max` with
    sufficient impressions — these are "striking distance" opportunities where
    a small content improvement could move the ranking to page 1.
    """
    df = fetch_top_queries(service, site_url, start_date, end_date)
    if df.empty:
        return df
    mask = (
        (df["position"] >= position_min)
        & (df["position"] <= position_max)
        & (df["impressions"] >= min_impressions)
    )
    result = df[mask].sort_values("impressions", ascending=False).copy()
    result["opportunity_score"] = (
        result["impressions"] * (1 - result["ctr"] / 100)
    ).round(0)
    return result


def fetch_verified_sites(service) -> List[str]:
    """Return list of GSC-verified site URLs for the authenticated account."""
    response = service.sites().list().execute()
    return [
        entry["siteUrl"]
        for entry in response.get("siteEntry", [])
        if entry.get("permissionLevel") in ("siteOwner", "siteFullUser", "siteRestrictedUser")
    ]
