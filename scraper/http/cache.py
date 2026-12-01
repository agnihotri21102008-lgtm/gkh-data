"""Disk-backed HTTP response cache with TTL support."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from scraper.config import CACHE_DIR


class DiskCache:
    """Stores raw HTML/JSON responses keyed by stable URL/method hash."""

    def __init__(self, cache_dir: Path = CACHE_DIR, ttl_seconds: int = 86400 * 5) -> None:
        self.cache_dir = cache_dir
        self.ttl_seconds = ttl_seconds
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _key_path(self, key: str) -> tuple[Path, Path]:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        sub = self.cache_dir / digest[:2]
        sub.mkdir(parents=True, exist_ok=True)
        return sub / f"{digest}.body", sub / f"{digest}.meta.json"

    def get(self, key: str, max_age_seconds: int | None = None) -> str | None:
        body_path, meta_path = self._key_path(key)
        if not body_path.exists() or not meta_path.exists():
            return None
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        ttl = self.ttl_seconds if max_age_seconds is None else max_age_seconds
        if time.time() - float(meta.get("ts", 0)) > ttl:
            return None
        return body_path.read_text(encoding="utf-8", errors="replace")

    def set(self, key: str, body: str, url: str) -> None:
        body_path, meta_path = self._key_path(key)
        body_path.write_text(body, encoding="utf-8")
        meta_path.write_text(
            json.dumps({"ts": time.time(), "url": url}),
            encoding="utf-8",
        )
