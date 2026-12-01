"""Shared ASP.NET At_a_glance postback and GridView1 parsing helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable
from urllib.parse import urljoin, urlparse
import logging
import re

from bs4 import BeautifulSoup

from scraper.http.client import PoliteHttpClient
from scraper.normalise.fiscal_year import normalise_fy, parse_indian_date
from scraper.normalise.names import clean_display_name
from scraper.normalise.numbers import parse_float, parse_int

logger = logging.getLogger("gkh.sources.base")

_HEADER_AS_ON_RE = re.compile(r"As\s+on\s+(\d{2}[-/]\d{2}[-/]\d{4})", re.I)


@dataclass(frozen=True)
class PortalUnit:
    code: str
    name: str


@dataclass(frozen=True)
class DiscoveredPanchayat:
    state_code: str
    state_name: str
    district_code: str
    district_name: str
    block_code: str
    block_name: str
    panchayat_code: str
    panchayat_name: str


@dataclass(frozen=True)
class AspNetPortalConfig:
    scheme: str  # "VBGRAMG" | "MGNREGA"
    at_a_glance_url: str
    ddl_state: str
    ddl_dist: str
    ddl_blk: str
    ddl_pan: str
    btn_proceed: str
    proceed_value: str = "View Detail"


@dataclass
class ParsedReport:
    scheme: str
    as_of: str
    fy_metrics: dict[str, dict[str, int | float | None]]
    missing_expected_labels: list[str]
    header_info: dict[str, str]


def extract_form_state(html: str) -> tuple[dict[str, str], dict[str, list[tuple[str, str, bool]]]]:
    soup = BeautifulSoup(html, "lxml")
    hiddens: dict[str, str] = {}
    for inp in soup.select('input[type="hidden"][name]'):
        hiddens[str(inp["name"])] = str(inp.get("value", ""))

    selects: dict[str, list[tuple[str, str, bool]]] = {}
    for sel in soup.select("select[name]"):
        opts: list[tuple[str, str, bool]] = []
        for opt in sel.find_all("option"):
            val = str(opt.get("value", ""))
            txt = clean_display_name(opt.get_text(" ", strip=True))
            is_sel = opt.has_attr("selected")
            opts.append((val, txt, is_sel))
        selects[str(sel["name"])] = opts
    return hiddens, selects


def build_post_payload(
    html: str,
    event_target: str,
    overrides: dict[str, str],
) -> dict[str, str]:
    hiddens, selects = extract_form_state(html)
    payload = dict(hiddens)
    for name, opts in selects.items():
        if not opts:
            continue
        chosen = next((v for v, _, sel in opts if sel), opts[0][0])
        payload[name] = chosen
    payload["__EVENTTARGET"] = event_target
    payload["__EVENTARGUMENT"] = ""
    payload.update(overrides)
    return payload


def _origin_headers(url: str) -> dict[str, str]:
    p = urlparse(url)
    return {"Referer": url, "Origin": f"{p.scheme}://{p.netloc}"}


def postback(
    client: PoliteHttpClient,
    url: str,
    html: str,
    target: str,
    value: str,
    extra: dict[str, str] | None = None,
) -> str:
    overrides = {target: value}
    if extra:
        overrides.update(extra)
    payload = build_post_payload(html, target, overrides)
    return client.post(url, payload, headers=_origin_headers(url))


def options_for(html: str, select_name: str) -> list[PortalUnit]:
    _, selects = extract_form_state(html)
    out: list[PortalUnit] = []
    for val, txt, _ in selects.get(select_name, []):
        if val and val.upper() != "ALL":
            out.append(PortalUnit(code=val, name=txt))
    return out


def extract_iframe_url(html: str, base_url: str) -> str | None:
    soup = BeautifulSoup(html, "lxml")
    for iframe in soup.find_all("iframe"):
        src = str(iframe.get("src", "")).strip()
        if "all_lvl_details" in src.lower():
            return urljoin(base_url, src)
    return None


def fetch_panchayat_iframe_html(
    client: PoliteHttpClient,
    config: AspNetPortalConfig,
    block_html: str,
    panchayat_code: str,
    *,
    cache_key: str | None = None,
) -> str:
    """Submit View Detail for a panchayat from its block-selected page and fetch iframe HTML."""
    if client.cache and cache_key:
        cached = client.cache.get(cache_key)
        if cached is not None:
            return cached

    # Try direct btproceed with ddl_pan set (saves one postback when ASP.NET accepts it)
    payload = build_post_payload(
        block_html,
        "",
        {
            config.ddl_pan: panchayat_code,
            config.btn_proceed: config.proceed_value,
        },
    )
    resp_html = client.post(
        config.at_a_glance_url,
        payload,
        headers=_origin_headers(config.at_a_glance_url),
    )
    iframe_url = extract_iframe_url(resp_html, config.at_a_glance_url)

    # Fallback: explicit ddl_pan postback then btproceed if iframe URL didn't target panchayat_code
    if not iframe_url or f"panchayat_code={panchayat_code}" not in iframe_url:
        pan_html = postback(client, config.at_a_glance_url, block_html, config.ddl_pan, panchayat_code)
        payload2 = build_post_payload(
            pan_html,
            "",
            {
                config.ddl_pan: panchayat_code,
                config.btn_proceed: config.proceed_value,
            },
        )
        resp_html = client.post(
            config.at_a_glance_url,
            payload2,
            headers=_origin_headers(config.at_a_glance_url),
        )
        iframe_url = extract_iframe_url(resp_html, config.at_a_glance_url)

    if not iframe_url:
        raise RuntimeError(f"No all_lvl_details iframe returned for {config.scheme} panchayat {panchayat_code}")

    return client.get(
        iframe_url,
        headers={"Referer": config.at_a_glance_url},
        cache_key=cache_key,
    )


def parse_at_a_glance_table(
    html: str,
    *,
    scheme: str,
    label_to_metric: dict[str, tuple[str, str]],
    required_labels: Iterable[str],
) -> ParsedReport:
    """Parse #GridView1 from all_lvl_details_new.aspx into per-FY metric dicts."""
    soup = BeautifulSoup(html, "lxml")
    table = soup.find("table", id="GridView1")
    if table is None:
        raise ValueError(f"Expected table#GridView1 not found in {scheme} HTML")

    rows = table.find_all("tr")
    if not rows:
        raise ValueError(f"Empty table#GridView1 in {scheme} HTML")

    # Header row: State/District/Block/Panchayat + "As on DD-MM-YYYY"
    header_text = clean_display_name(rows[0].get_text(" ", strip=True))
    m_date = _HEADER_AS_ON_RE.search(header_text)
    if not m_date:
        raise ValueError(f"Could not find 'As on DD-MM-YYYY' in header: {header_text!r}")
    as_of = parse_indian_date(m_date.group(1))

    header_info: dict[str, str] = {}
    for key in ("State", "District", "Block", "Panchayat"):
        m = re.search(rf"{key}\s*:\s*([^:]+?)(?=\s+(?:State|District|Block|Panchayat|As on)\b|$)", header_text, re.I)
        if m:
            header_info[key.lower()] = clean_display_name(m.group(1))

    fy_columns: list[str] = []
    jobcard_metrics: dict[str, int | float | None] = {}
    fy_metrics: dict[str, dict[str, int | float | None]] = {}
    seen_labels: set[str] = set()

    # Normalise lookup dict keys
    norm_lookup = {clean_display_name(k).lower(): v for k, v in label_to_metric.items()}

    for tr in rows[1:]:
        cells = [clean_display_name(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])]
        if not cells:
            continue
        label = cells[0]
        label_norm = label.lower()

        # Detect Section II Progress header row containing FY columns
        if "progress" in label_norm and any("fy" in c.lower() for c in cells[1:]):
            fy_columns = []
            for c in cells[1:]:
                if "fy" in c.lower():
                    fy = normalise_fy(c)
                    fy_columns.append(fy)
                    fy_metrics.setdefault(fy, dict(jobcard_metrics))
            continue

        seen_labels.add(label_norm)
        spec = norm_lookup.get(label_norm)
        if spec is None:
            continue

        metric_key, value_kind = spec
        parser_fn = parse_int if value_kind == "int" else parse_float

        if not fy_columns:
            # Section I (Job Card) appears before FY header and applies as current snapshot
            val = parser_fn(cells[1]) if len(cells) > 1 else None
            jobcard_metrics[metric_key] = val
        else:
            for idx, fy in enumerate(fy_columns):
                cell_val = cells[idx + 1] if idx + 1 < len(cells) else None
                fy_metrics[fy][metric_key] = parser_fn(cell_val)

    # Ensure jobcard_metrics are propagated to latest FY if Progress had columns
    if fy_columns:
        latest_fy = fy_columns[0]
        for k, v in jobcard_metrics.items():
            fy_metrics[latest_fy].setdefault(k, v)

    missing_labels = [
        lbl for lbl in required_labels if clean_display_name(lbl).lower() not in seen_labels
    ]
    if missing_labels:
        logger.warning("%s schema drift warning — missing expected rows: %s", scheme, missing_labels)

    return ParsedReport(
        scheme=scheme,
        as_of=as_of,
        fy_metrics=fy_metrics,
        missing_expected_labels=missing_labels,
        header_info=header_info,
    )
