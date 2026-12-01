"""Fetch VB-G RAM G panchayat report HTML and optional delayed-payment pending amounts."""

from __future__ import annotations

from urllib.parse import urljoin
import logging
import re

from bs4 import BeautifulSoup

from scraper.http.client import PoliteHttpClient
from scraper.normalise.names import clean_display_name, normalise_for_match
from scraper.normalise.numbers import parse_float
from scraper.normalise.units import rupees_to_lakh
from scraper.sources.base import fetch_panchayat_iframe_html
from scraper.sources.vbgramg.discover import VBGRAMG_CONFIG

logger = logging.getLogger("gkh.sources.vbgramg.fetch")

STATE_SRE_URL = "https://vbgramg.dord.gov.in/vbgramg/statepage1.aspx?level=SRE"


def fetch_vbgramg_panchayat_html(
    client: PoliteHttpClient,
    block_html: str,
    panchayat_code: str,
    *,
    fy: str = "2026-27",
) -> str:
    cache_key = f"vbgramg:{fy}:{panchayat_code}"
    return fetch_panchayat_iframe_html(
        client,
        VBGRAMG_CONFIG,
        block_html,
        panchayat_code,
        cache_key=cache_key,
    )


def fetch_delayed_payment_by_block(
    client: PoliteHttpClient,
    state_name: str,
    district_name: str,
    block_name: str,
) -> dict[str, float]:
    """Fetch R14.5 Delayed Payment for one block; returns {normalised_gp_name: pending_lakh}."""
    cache_key = f"vbgramg:delayed:{normalise_for_match(state_name)}:{normalise_for_match(district_name)}:{normalise_for_match(block_name)}"
    try:
        sre_html = client.get(STATE_SRE_URL)
        sre_soup = BeautifulSoup(sre_html, "lxml")
        st_norm = normalise_for_match(state_name)
        home_url = next(
            (
                urljoin(STATE_SRE_URL, str(a["href"])).replace("http://vbgramgrep.dord.gov.in", "https://vbgramgrep.dord.gov.in")
                for a in sre_soup.select("a[href]")
                if "homestciti.aspx" in str(a["href"]).lower()
                and normalise_for_match(a.get_text()) == st_norm
            ),
            None,
        )
        if not home_url:
            return {}

        home_html = client.get(home_url, headers={"Referer": STATE_SRE_URL})
        home_soup = BeautifulSoup(home_html, "lxml")
        delayed_url = next(
            (
                urljoin(home_url, str(a["href"]))
                for a in home_soup.select("a[href]")
                if "delayed_payment.aspx" in str(a["href"]).lower()
            ),
            None,
        )
        if not delayed_url:
            return {}

        st_doc = client.get(delayed_url, headers={"Referer": home_url})
        dist_url = _find_matching_link(st_doc, delayed_url, district_name)
        if not dist_url:
            return {}

        dist_doc = client.get(dist_url, headers={"Referer": delayed_url})
        blk_url = _find_matching_link(dist_doc, dist_url, block_name)
        if not blk_url:
            return {}

        blk_doc = client.get(blk_url, headers={"Referer": dist_url}, cache_key=cache_key)
        return _parse_delayed_payment_block_table(blk_doc)
    except Exception as exc:
        logger.debug("Delayed payment fetch skipped for %s/%s: %s", district_name, block_name, exc)
        return {}


def _find_matching_link(html: str, base_url: str, target_name: str) -> str | None:
    soup = BeautifulSoup(html, "lxml")
    want = normalise_for_match(target_name)
    for a in soup.select("a[href]"):
        if "delayed_payment.aspx" in str(a["href"]).lower() and normalise_for_match(a.get_text()) == want:
            return urljoin(base_url, str(a["href"]))
    return None


def _parse_delayed_payment_block_table(html: str) -> dict[str, float]:
    soup = BeautifulSoup(html, "lxml")
    out: dict[str, float] = {}
    for table in soup.find_all("table"):
        text = table.get_text(" ", strip=True).lower()
        if "total delayed payment" not in text or "panchayat" not in text:
            continue
        for tr in table.find_all("tr"):
            cells = [clean_display_name(td.get_text(" ", strip=True)) for td in tr.find_all("td")]
            # Data rows have numeric S.No in col 0, Panchayat name in col 1, Total Delayed Amount at col 15 (-3 from end)
            if len(cells) >= 18 and re.fullmatch(r"\d+", cells[0]):
                gp_name = normalise_for_match(cells[1])
                amt_rs = parse_float(cells[15])
                if gp_name and amt_rs is not None:
                    # R14.5 reports Amount Involved in Rupees -> convert to Lakhs
                    out[gp_name] = rupees_to_lakh(amt_rs) or 0.0
    return out
