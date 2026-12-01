"""Build data/index/freshness.json tracking last successful update per block."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from pathlib import Path
import json

from scraper.config import DATA_DIR

IST = timezone(timedelta(hours=5, minutes=30))


def rebuild_freshness(data_dir: Path = DATA_DIR, generated_at: str | None = None) -> Path:
    ts = generated_at or datetime.now(IST).isoformat(timespec="seconds")
    blocks_meta: dict[str, dict] = {}

    for shard_path in sorted(data_dir.glob("*/*/*.json")):
        if shard_path.parts[-3] in {"index", "works"}:
            continue
        shard = json.loads(shard_path.read_text(encoding="utf-8"))
        bk_lgd = shard["block"]["lgd"]
        as_ofs = [
            period["asOf"]
            for p in shard.get("panchayats", [])
            for y in p.get("years", [])
            for period in y.get("periods", [])
            if period.get("asOf")
        ]
        latest_as_of = max(as_ofs) if as_ofs else shard["generatedAt"][:10]
        blocks_meta[bk_lgd] = {
            "stateLgd": shard["state"]["lgd"],
            "districtLgd": shard["district"]["lgd"],
            "updatedAt": shard["generatedAt"],
            "asOf": latest_as_of,
            "panchayatCount": len(shard.get("panchayats", [])),
        }

    out_path = data_dir / "index" / "freshness.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "schemaVersion": 1,
                "generatedAt": ts,
                "blocks": blocks_meta,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return out_path
