"""JSON Schema validator for block shards, works shards, and indexes."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import json

from jsonschema import Draft202012Validator

from scraper.config import DATA_DIR, SCHEMAS_DIR


def load_schema(filename: str, schemas_dir: Path = SCHEMAS_DIR) -> dict[str, Any]:
    return json.loads((schemas_dir / filename).read_text(encoding="utf-8"))


def validate_against_schema(payload: Any, schema_filename: str, schemas_dir: Path = SCHEMAS_DIR) -> list[str]:
    schema = load_schema(schema_filename, schemas_dir=schemas_dir)
    validator = Draft202012Validator(schema)
    return [f"{list(err.path)}: {err.message}" for err in validator.iter_errors(payload)]


def validate_data_directory(data_dir: Path = DATA_DIR, schemas_dir: Path = SCHEMAS_DIR) -> list[str]:
    errors: list[str] = []
    for shard_path in sorted(data_dir.glob("*/*/*.json")):
        if shard_path.parts[-3] in {"index", "works"}:
            continue
        payload = json.loads(shard_path.read_text(encoding="utf-8"))
        for msg in validate_against_schema(payload, "block-shard.schema.json", schemas_dir):
            errors.append(f"{shard_path}: {msg}")

    works_dir = data_dir / "works"
    if works_dir.exists():
        for wpath in sorted(works_dir.glob("*.json")):
            payload = json.loads(wpath.read_text(encoding="utf-8"))
            for msg in validate_against_schema(payload, "works-shard.schema.json", schemas_dir):
                errors.append(f"{wpath}: {msg}")

    index_dir = data_dir / "index"
    if index_dir.exists():
        for ipath in sorted(index_dir.rglob("*.json")):
            payload = json.loads(ipath.read_text(encoding="utf-8"))
            for msg in validate_against_schema(payload, "index.schema.json", schemas_dir):
                errors.append(f"{ipath}: {msg}")

    return errors
