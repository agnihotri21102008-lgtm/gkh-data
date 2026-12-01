"""Build and persist validated block JSON shards from parsed portal reports."""

from __future__ import annotations

import csv
from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
import json
import logging

from scraper.config import DATA_DIR, MAPPINGS_DIR
from scraper.models.geography import (
    GeoUnit,
    LgdBlockRow,
    LgdDistrictRow,
    LgdMaps,
    LgdPanchayatRow,
    LgdStateRow,
)
from scraper.models.metrics import MetricsSet, MetricValue
from scraper.models.shard import BlockShard, PanchayatEntry, PeriodEntry, SourceIds, YearEntry
from scraper.normalise.era_split import period_for_source
from scraper.normalise.metric_state import evaluate_metric_state
from scraper.normalise.names import clean_display_name, is_devanagari, normalise_for_match, phonetic_key
from scraper.sources.base import ParsedReport

logger = logging.getLogger("gkh.build.block_shards")
IST = timezone(timedelta(hours=5, minutes=30))

METRIC_KEYS = (
    "fundsAvailableLakh",
    "expenditureLakh",
    "wageExpLakh",
    "materialExpLakh",
    "jobCardHouseholds",
    "activeWorkers",
    "householdsWorked",
    "persondays",
    "avgDaysPerHousehold",
    "householdsCompletedGuarantee",
    "paymentsOnTimePct",
    "pendingWagesLakh",
)


def load_lgd_maps(mappings_dir: Path = MAPPINGS_DIR) -> LgdMaps:
    states = [
        LgdStateRow(**row)
        for row in _read_csv(mappings_dir / "lgd-states.csv")
    ]
    districts = [
        LgdDistrictRow(**row)
        for row in _read_csv(mappings_dir / "lgd-districts.csv")
    ]
    blocks = [
        LgdBlockRow(**row)
        for row in _read_csv(mappings_dir / "lgd-blocks.csv")
    ]
    panchayats = [
        LgdPanchayatRow(**row)
        for row in _read_csv(mappings_dir / "lgd-panchayats.csv")
    ]
    overrides: dict[tuple[str, str], str] = {}
    ov_path = mappings_dir / "portal-to-lgd.overrides.csv"
    if ov_path.exists():
        for row in _read_csv(ov_path):
            overrides[(row["level"].strip().lower(), row["portal_code"].strip())] = row["lgd_code"].strip()

    return LgdMaps(
        states=states,
        districts=districts,
        blocks=blocks,
        panchayats=panchayats,
        overrides=overrides,
    )


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def resolve_district(maps: LgdMaps, state_lgd: str, portal_code: str, portal_name: str) -> LgdDistrictRow | None:
    ov = maps.overrides.get(("district", portal_code))
    if ov:
        hit = next((d for d in maps.districts if d.lgd == ov), None)
        if hit:
            return hit
    want = normalise_for_match(portal_name, strip_suffixes=True)
    candidates = [d for d in maps.districts if d.state_lgd == state_lgd]
    for d in candidates:
        if normalise_for_match(d.name_en, strip_suffixes=True) == want:
            return d
    return _best_fuzzy(want, candidates, lambda d: d.name_en)


def resolve_block(maps: LgdMaps, district_lgd: str, portal_code: str, portal_name: str) -> LgdBlockRow | None:
    ov = maps.overrides.get(("block", portal_code))
    if ov:
        hit = next((b for b in maps.blocks if b.lgd == ov), None)
        if hit:
            return hit
    want = normalise_for_match(portal_name, strip_suffixes=True)
    candidates = [b for b in maps.blocks if b.district_lgd == district_lgd]
    for b in candidates:
        if normalise_for_match(b.name_en, strip_suffixes=True) == want:
            return b
    want_ph = phonetic_key(portal_name)
    for b in candidates:
        if phonetic_key(b.name_en) == want_ph:
            return b
    return _best_fuzzy(want, candidates, lambda b: b.name_en)


def resolve_panchayat(
    maps: LgdMaps,
    block_lgd: str,
    portal_code: str,
    portal_name: str,
) -> LgdPanchayatRow | None:
    ov = maps.overrides.get(("panchayat", portal_code))
    if ov:
        hit = next((p for p in maps.panchayats if p.lgd == ov), None)
        if hit:
            return hit

    candidates = [p for p in maps.panchayats if p.block_lgd == block_lgd]
    want = normalise_for_match(portal_name, strip_suffixes=True)
    if is_devanagari(portal_name):
        for p in candidates:
            if normalise_for_match(p.name_hi) == want:
                return p
        hit = _best_fuzzy(want, candidates, lambda p: p.name_hi, threshold=0.84)
        if hit:
            return hit
        # Fall back to phonetic transliteration against English LGD names
        want_ph = phonetic_key(portal_name)
        for p in candidates:
            if phonetic_key(p.name_en) == want_ph:
                return p
        return _best_fuzzy(want_ph, candidates, lambda p: phonetic_key(p.name_en), threshold=0.78)

    for p in candidates:
        if normalise_for_match(p.name_en, strip_suffixes=True) == want:
            return p
    want_ph = phonetic_key(portal_name)
    for p in candidates:
        if phonetic_key(p.name_en) == want_ph:
            return p
    return _best_fuzzy(want, candidates, lambda p: p.name_en, threshold=0.82)


def _best_fuzzy(want: str, items: list[Any], key_fn: Any, threshold: float = 0.86) -> Any | None:
    if not want or not items:
        return None
    best_item = None
    best_score = 0.0
    for it in items:
        cand = normalise_for_match(key_fn(it), strip_suffixes=True)
        if not cand:
            continue
        score = SequenceMatcher(None, want, cand).ratio()
        if score > best_score:
            best_score = score
            best_item = it
    return best_item if best_score >= threshold else None


def build_metrics_set(
    raw_metrics: dict[str, int | float | None],
    *,
    as_of: str,
    scheme: str,
    fy: str,
) -> MetricsSet:
    is_transition_zero = (
        scheme == "VBGRAMG"
        and fy == "2026-27"
        and (raw_metrics.get("expenditureLakh") or 0) == 0
        and (raw_metrics.get("persondays") or 0) == 0
    )
    built: dict[str, MetricValue] = {}
    for key in METRIC_KEYS:
        val = raw_metrics.get(key)
        built[key] = evaluate_metric_state(
            val,
            as_of=as_of,
            scheme=scheme,
            fy=fy,
            is_partial_period=is_transition_zero and val is not None,
        )
    return MetricsSet(**built)


def build_panchayat_entry(
    *,
    lgd: str,
    name_hi: str,
    name_en: str,
    vbgramg_code: str | None,
    nrega_code: str | None,
    vbgramg_report: ParsedReport | None,
    nrega_report: ParsedReport | None,
    pending_wages_lakh: float | None = None,
) -> PanchayatEntry:
    years_map: dict[str, list[PeriodEntry]] = {}

    if nrega_report is not None:
        for fy, m in nrega_report.fy_metrics.items():
            spec = period_for_source(fy, "MGNREGA", nrega_report.as_of)
            metrics_set = build_metrics_set(
                m,
                as_of=nrega_report.as_of,
                scheme="MGNREGA",
                fy=fy,
            )
            years_map.setdefault(fy, []).append(
                PeriodEntry(
                    scheme="MGNREGA",
                    from_=spec.date_from,
                    to=spec.date_to,
                    guaranteedDays=100,
                    asOf=nrega_report.as_of,
                    metrics=metrics_set,
                )
            )

    if vbgramg_report is not None:
        for fy, m in vbgramg_report.fy_metrics.items():
            enriched = dict(m)
            if pending_wages_lakh is not None:
                enriched["pendingWagesLakh"] = pending_wages_lakh
            spec = period_for_source(fy, "VBGRAMG", vbgramg_report.as_of)
            metrics_set = build_metrics_set(
                enriched,
                as_of=vbgramg_report.as_of,
                scheme="VBGRAMG",
                fy=fy,
            )
            years_map.setdefault(fy, []).append(
                PeriodEntry(
                    scheme="VBGRAMG",
                    from_=spec.date_from,
                    to=spec.date_to,
                    guaranteedDays=125,
                    asOf=vbgramg_report.as_of,
                    metrics=metrics_set,
                )
            )

    year_entries = [
        YearEntry(
            fy=fy,
            periods=sorted(periods, key=lambda p: p.from_),
        )
        for fy, periods in sorted(years_map.items(), reverse=True)
    ]

    return PanchayatEntry(
        lgd=lgd,
        nameHi=clean_display_name(name_hi) or clean_display_name(name_en),
        nameEn=clean_display_name(name_en) or clean_display_name(name_hi),
        sourceIds=SourceIds(vbgramg=vbgramg_code, nrega=nrega_code),
        years=year_entries,
    )


def build_block_shard(
    *,
    state: GeoUnit,
    district: GeoUnit,
    block: GeoUnit,
    panchayats: list[PanchayatEntry],
    generated_at: str | None = None,
) -> BlockShard:
    ts = generated_at or datetime.now(IST).isoformat(timespec="seconds")
    ordered = sorted(panchayats, key=lambda p: p.nameEn.lower())
    return BlockShard(
        schemaVersion=1,
        block=block,
        district=district,
        state=state,
        generatedAt=ts,
        panchayats=ordered,
    )


def write_block_shard(shard: BlockShard, data_dir: Path = DATA_DIR) -> Path:
    out_path = data_dir / shard.state.lgd / shard.district.lgd / f"{shard.block.lgd}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = shard.model_dump(by_alias=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path
