"""Discover districts, blocks, and panchayats from legacy MGNREGA At_a_glance.aspx."""

from __future__ import annotations

from scraper.config import NREGA_AT_A_GLANCE_URL
from scraper.http.client import PoliteHttpClient
from scraper.sources.base import (
    AspNetPortalConfig,
    DiscoveredPanchayat,
    PortalUnit,
    options_for,
    postback,
)

NREGA_CONFIG = AspNetPortalConfig(
    scheme="MGNREGA",
    at_a_glance_url=NREGA_AT_A_GLANCE_URL,
    ddl_state="ddl_state",
    ddl_dist="ddl_dist",
    ddl_blk="ddl_blk",
    ddl_pan="ddl_pan",
    btn_proceed="btproceed",
    proceed_value="View Detail",
)


def discover_districts(client: PoliteHttpClient, portal_state_code: str) -> tuple[str, list[PortalUnit]]:
    home_html = client.get(NREGA_CONFIG.at_a_glance_url)
    state_html = postback(client, NREGA_CONFIG.at_a_glance_url, home_html, NREGA_CONFIG.ddl_state, portal_state_code)
    dists = options_for(state_html, NREGA_CONFIG.ddl_dist)
    return state_html, dists


def discover_blocks(client: PoliteHttpClient, state_html: str, portal_district_code: str) -> tuple[str, list[PortalUnit]]:
    dist_html = postback(client, NREGA_CONFIG.at_a_glance_url, state_html, NREGA_CONFIG.ddl_dist, portal_district_code)
    blks = options_for(dist_html, NREGA_CONFIG.ddl_blk)
    return dist_html, blks


def discover_panchayats(
    client: PoliteHttpClient,
    dist_html: str,
    *,
    state_code: str,
    state_name: str,
    district_code: str,
    district_name: str,
    block_code: str,
    block_name: str,
) -> tuple[str, list[DiscoveredPanchayat]]:
    blk_html = postback(client, NREGA_CONFIG.at_a_glance_url, dist_html, NREGA_CONFIG.ddl_blk, block_code)
    pans = options_for(blk_html, NREGA_CONFIG.ddl_pan)
    out = [
        DiscoveredPanchayat(
            state_code=state_code,
            state_name=state_name,
            district_code=district_code,
            district_name=district_name,
            block_code=block_code,
            block_name=block_name,
            panchayat_code=p.code,
            panchayat_name=p.name,
        )
        for p in pans
    ]
    return blk_html, out
