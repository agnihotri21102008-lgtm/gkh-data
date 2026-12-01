"""Emit data/run-report.json summarizing each pipeline run."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json

from scraper.config import DATA_DIR

IST = timezone(timedelta(hours=5, minutes=30))


@dataclass
class RunReport:
    startedAt: str
    finishedAt: str = ""
    durationSeconds: float = 0.0
    stateLgd: str = "8"
    blocksAttempted: int = 0
    blocksSucceeded: int = 0
    blocksFailed: int = 0
    panchayatsParsed: int = 0
    failedUnits: list[dict[str, str]] = field(default_factory=list)
    schemaDriftWarnings: list[str] = field(default_factory=list)
    lgdUnmatched: list[dict[str, str]] = field(default_factory=list)

    def write(self, data_dir: Path = DATA_DIR) -> Path:
        out_path = data_dir / "run-report.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return out_path


def now_ist_iso() -> str:
    return datetime.now(IST).isoformat(timespec="seconds")
