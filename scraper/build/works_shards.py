"""Build optional works/{blockLgd}.json shards when work-level source data is available."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any
import json

from scraper.config import DATA_DIR

IST = timezone(timedelta(hours=5, minutes=30))


def write_works_shard(
    block_lgd: str,
    panchayat_works: dict[str, list[dict[str, Any]]],
    *,
    data_dir: Path = DATA_DIR,
    generated_at: str | None = None,
) -> Path:
    """Persist a validated works shard under data/works/{blockLgd}.json."""
    out_dir = data_dir / "works"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{block_lgd}.json"
    payload = {
        "schemaVersion": 1,
        "blockLgd": block_lgd,
        "generatedAt": generated_at or datetime.now(IST).isoformat(timespec="seconds"),
        "panchayats": panchayat_works,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path
