"""Open data and LGD Parquet directory sync."""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path
from typing import Any

import duckdb
import requests

from scraper.config import LGD_METADATA_URL, MAPPINGS_DIR, USER_AGENT

logger = logging.getLogger("gkh.sources.opendata")

PORTAL_STATE_CODES = {
    "8": "27",   # Rajasthan
    "23": "17",  # Madhya Pradesh
    "9": "31",   # Uttar Pradesh
    "10": "05",  # Bihar
}

STATE_HI_NAMES = {
    "8": "राजस्थान",
    "23": "मध्य प्रदेश",
    "9": "उत्तर प्रदेश",
    "10": "बिहार",
}


def sync_lgd_mappings(state_lgd: str = "8", mappings_dir: Path = MAPPINGS_DIR) -> dict[str, int]:
    """Download official LGD Parquet snapshots and write CSVs for the target state."""
    mappings_dir.mkdir(parents=True, exist_ok=True)
    resp = requests.get(LGD_METADATA_URL, headers={"User-Agent": USER_AGENT}, timeout=30)
    resp.raise_for_status()
    meta = resp.json()
    ds = meta["datasets"]

    def parquet_url(name: str) -> str:
        entry = ds[name]
        daily = entry.get("daily") or entry.get("monthly")
        return str(daily["file"]["url"])

    states_url = parquet_url("states")
    dists_url = parquet_url("districts")
    blocks_url = parquet_url("blocks")
    pri_url = parquet_url("pri_local_bodies")
    vbb_url = parquet_url("villages_by_blocks")

    con = duckdb.connect()

    # 1. States
    states_rows = con.execute(
        f"""
        SELECT state_code, state_name, COALESCE(NULLIF(TRIM(state_name_local), ''), state_name)
        FROM read_parquet('{states_url}')
        WHERE state_code = ?
        ORDER BY state_name
        """,
        [state_lgd],
    ).fetchall()
    _write_csv(
        mappings_dir / "lgd-states.csv",
        ["lgd", "name_en", "name_hi", "portal_state_code"],
        [
            [
                str(r[0]),
                str(r[1]).strip(),
                STATE_HI_NAMES.get(str(r[0]), str(r[2]).strip()),
                PORTAL_STATE_CODES.get(str(r[0]), ""),
            ]
            for r in states_rows
        ],
    )

    # 2. Districts
    dist_rows = con.execute(
        f"""
        SELECT district_code, state_code, district_name
        FROM read_parquet('{dists_url}')
        WHERE state_code = ?
        ORDER BY district_name
        """,
        [state_lgd],
    ).fetchall()
    _write_csv(
        mappings_dir / "lgd-districts.csv",
        ["lgd", "state_lgd", "name_en", "name_hi"],
        [[str(r[0]), str(r[1]), str(r[2]).strip(), str(r[2]).strip()] for r in dist_rows],
    )

    # 3. Blocks
    blk_rows = con.execute(
        f"""
        SELECT block_code, district_code, state_code, block_name,
               COALESCE(NULLIF(TRIM(block_name_local), ''), block_name)
        FROM read_parquet('{blocks_url}')
        WHERE state_code = ?
        ORDER BY district_code, block_name
        """,
        [state_lgd],
    ).fetchall()
    _write_csv(
        mappings_dir / "lgd-blocks.csv",
        ["lgd", "district_lgd", "state_lgd", "name_en", "name_hi"],
        [
            [str(r[0]), str(r[1]), str(r[2]), str(r[3]).strip(), str(r[4]).strip()]
            for r in blk_rows
        ],
    )

    # 4. Gram Panchayats joined with Block LGD via villages_by_blocks
    gp_rows = con.execute(
        f"""
        WITH gp_blk AS (
            SELECT DISTINCT
                vb.local_body_code AS gp_lgd,
                FIRST(vb.block_code) AS block_lgd,
                FIRST(vb.district_code) AS district_lgd
            FROM read_parquet('{vbb_url}') vb
            WHERE vb.state_code = ?
              AND vb.local_body_code IS NOT NULL
              AND vb.block_code IS NOT NULL
            GROUP BY vb.local_body_code
        )
        SELECT
            p.local_body_code,
            gb.block_lgd,
            gb.district_lgd,
            p.state_code,
            p.local_body_name,
            COALESCE(NULLIF(TRIM(p.local_body_name_local), ''), p.local_body_name)
        FROM read_parquet('{pri_url}') p
        JOIN gp_blk gb ON p.local_body_code = gb.gp_lgd
        WHERE p.state_code = ?
          AND p.local_body_type_name = 'Gram Panchayat'
        ORDER BY gb.district_lgd, gb.block_lgd, p.local_body_name
        """,
        [state_lgd, state_lgd],
    ).fetchall()
    _write_csv(
        mappings_dir / "lgd-panchayats.csv",
        ["lgd", "block_lgd", "district_lgd", "state_lgd", "name_en", "name_hi"],
        [
            [str(r[0]), str(r[1]), str(r[2]), str(r[3]), str(r[4]).strip(), str(r[5]).strip()]
            for r in gp_rows
        ],
    )

    counts = {
        "states": len(states_rows),
        "districts": len(dist_rows),
        "blocks": len(blk_rows),
        "panchayats": len(gp_rows),
    }
    logger.info("Synced LGD mappings for state %s: %s", state_lgd, counts)
    return counts


def fetch_datagov_resource(resource_id: str, api_key: str, limit: int = 100) -> dict[str, Any]:
    """Optional helper for data.gov.in OGD API datasets when an API key is supplied."""
    url = f"https://api.data.gov.in/resource/{resource_id}"
    resp = requests.get(
        url,
        params={"api-key": api_key, "format": "json", "limit": limit},
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    resp.raise_for_status()
    return dict(resp.json())


def _write_csv(path: Path, headers: list[str], rows: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(headers)
        writer.writerows(rows)
