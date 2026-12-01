"""Fetch legacy MGNREGA panchayat report HTML."""

from __future__ import annotations

from scraper.http.client import PoliteHttpClient
from scraper.sources.base import fetch_panchayat_iframe_html
from scraper.sources.nrega_legacy.discover import NREGA_CONFIG


def fetch_nrega_panchayat_html(
    client: PoliteHttpClient,
    block_html: str,
    panchayat_code: str,
    *,
    fy: str = "2026-27",
) -> str:
    # Historical MGNREGA numbers are static post-June 2026, so cache key can be reused across runs
    cache_key = f"nrega_legacy:{fy}:{panchayat_code}"
    return fetch_panchayat_iframe_html(
        client,
        NREGA_CONFIG,
        block_html,
        panchayat_code,
        cache_key=cache_key,
    )
