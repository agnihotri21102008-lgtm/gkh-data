"""Pipeline configuration and constants."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SCHEMAS_DIR = ROOT_DIR / "schemas"
MAPPINGS_DIR = ROOT_DIR / "mappings"
CACHE_DIR = ROOT_DIR / "scraper" / ".cache"

USER_AGENT = (
    "GaonKaHisaab-DataPipeline/0.1 (+https://github.com/agnihotri21102008-lgtm/gkh-data)"
)

VBGRAMG_BASE_URL = "https://vbgramgrep.dord.gov.in/VBGRAMG"
VBGRAMG_AT_A_GLANCE_URL = f"{VBGRAMG_BASE_URL}/vbgramg_ataglance/At_a_glance.aspx"

NREGA_BASE_URL = "https://mnregaweb2.dord.gov.in/netnrega"
NREGA_AT_A_GLANCE_URL = f"{NREGA_BASE_URL}/nrega_ataglance/At_a_glance.aspx"

LGD_METADATA_URL = "https://ramseraph.github.io/opendata/lgd/data/metadata.json"

ERA_TRANSITION_DATE = "2026-07-01"
DEFAULT_RATE_LIMIT_RPS = float(os.environ.get("GKH_RATE_LIMIT_RPS", "1.0"))
DEFAULT_MAX_RETRIES = 3
DEFAULT_TIMEOUT_SECS = 30
STALE_THRESHOLD_DAYS = 30


@dataclass(frozen=True)
class RunConfig:
    state_lgd: str = "8"
    district_lgd: str | None = None
    block_lgd: str | None = None
    max_blocks: int | None = None
    max_panchayats_per_block: int | None = None
    rate_limit_rps: float = DEFAULT_RATE_LIMIT_RPS
    use_cache: bool = True
    current_fy: str = "2026-27"
