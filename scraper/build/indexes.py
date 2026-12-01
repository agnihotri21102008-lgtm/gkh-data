"""Build hierarchical geography and Fuse.js search indexes from committed block shards."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from pathlib import Path
import json

from scraper.config import DATA_DIR

IST = timezone(timedelta(hours=5, minutes=30))


def rebuild_indexes(data_dir: Path = DATA_DIR, generated_at: str | None = None) -> dict[str, int]:
    """Scan block shards under data/{state}/{district}/{block}.json and emit index/*.json."""
    ts = generated_at or datetime.now(IST).isoformat(timespec="seconds")
    index_dir = data_dir / "index"
    index_dir.mkdir(parents=True, exist_ok=True)

    states_acc: dict[str, dict] = {}
    districts_by_state: dict[str, dict[str, dict]] = {}
    blocks_by_state: dict[str, list[dict]] = {}
    search_by_state: dict[str, list[list[str]]] = {}

    for shard_path in sorted(data_dir.glob("*/*/*.json")):
        if shard_path.parts[-3] in {"index", "works"}:
            continue
        shard = json.loads(shard_path.read_text(encoding="utf-8"))
        st = shard["state"]
        dt = shard["district"]
        bk = shard["block"]
        pans = shard.get("panchayats", [])
        pan_count = len(pans)

        st_entry = states_acc.setdefault(
            st["lgd"],
            {
                "lgd": st["lgd"],
                "nameHi": st["nameHi"],
                "nameEn": st["nameEn"],
                "districtCount": 0,
                "blockCount": 0,
                "panchayatCount": 0,
            },
        )
        st_entry["blockCount"] += 1
        st_entry["panchayatCount"] += pan_count

        dt_map = districts_by_state.setdefault(st["lgd"], {})
        dt_entry = dt_map.setdefault(
            dt["lgd"],
            {
                "lgd": dt["lgd"],
                "nameHi": dt["nameHi"],
                "nameEn": dt["nameEn"],
                "blockCount": 0,
                "panchayatCount": 0,
            },
        )
        dt_entry["blockCount"] += 1
        dt_entry["panchayatCount"] += pan_count

        blocks_by_state.setdefault(st["lgd"], []).append(
            {
                "lgd": bk["lgd"],
                "districtLgd": dt["lgd"],
                "nameHi": bk["nameHi"],
                "nameEn": bk["nameEn"],
                "panchayatCount": pan_count,
            }
        )

        search_list = search_by_state.setdefault(st["lgd"], [])
        for p in pans:
            search_list.append([p["lgd"], p["nameHi"], p["nameEn"], bk["lgd"]])

    for st_lgd, dt_map in districts_by_state.items():
        states_acc[st_lgd]["districtCount"] = len(dt_map)
        st_idx_dir = index_dir / st_lgd
        st_idx_dir.mkdir(parents=True, exist_ok=True)

        districts_payload = {
            "schemaVersion": 1,
            "stateLgd": st_lgd,
            "generatedAt": ts,
            "districts": sorted(dt_map.values(), key=lambda x: x["nameEn"].lower()),
        }
        (st_idx_dir / "districts.json").write_text(
            json.dumps(districts_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        blocks_payload = {
            "schemaVersion": 1,
            "stateLgd": st_lgd,
            "generatedAt": ts,
            "blocks": sorted(blocks_by_state.get(st_lgd, []), key=lambda x: x["nameEn"].lower()),
        }
        (st_idx_dir / "blocks.json").write_text(
            json.dumps(blocks_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        search_rows = sorted(search_by_state.get(st_lgd, []), key=lambda r: r[2].lower())
        (st_idx_dir / "search.json").write_text(
            json.dumps(search_rows, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    states_payload = {
        "schemaVersion": 1,
        "generatedAt": ts,
        "states": sorted(states_acc.values(), key=lambda x: x["nameEn"].lower()),
    }
    (index_dir / "states.json").write_text(
        json.dumps(states_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "states": len(states_acc),
        "blocks": sum(len(v) for v in blocks_by_state.values()),
        "panchayats": sum(len(v) for v in search_by_state.values()),
    }
