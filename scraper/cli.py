"""Command-line entrypoint for Gaon Ka Hisaab data pipeline."""

from __future__ import annotations

import argparse
import logging
import sys
import time

from scraper.build.block_shards import (
    build_block_shard,
    build_panchayat_entry,
    load_lgd_maps,
    resolve_block,
    resolve_district,
    resolve_panchayat,
    write_block_shard,
)
from scraper.build.freshness import rebuild_freshness
from scraper.build.indexes import rebuild_indexes
from scraper.config import DATA_DIR, DEFAULT_RATE_LIMIT_RPS
from scraper.http.client import PoliteHttpClient
from scraper.logging_setup import setup_logging
from scraper.models.geography import GeoUnit
from scraper.normalise.names import clean_display_name, is_devanagari, normalise_for_match
from scraper.report.github_issue import notify_schema_drift
from scraper.report.run_report import RunReport, now_ist_iso
from scraper.sources.nrega_legacy.discover import (
    discover_blocks as nrega_discover_blocks,
    discover_districts as nrega_discover_districts,
    discover_panchayats as nrega_discover_panchayats,
)
from scraper.sources.nrega_legacy.fetch import fetch_nrega_panchayat_html
from scraper.sources.nrega_legacy.parse import parse_nrega_legacy_html
from scraper.sources.opendata.datagov import sync_lgd_mappings
from scraper.sources.vbgramg.discover import (
    discover_blocks as vb_discover_blocks,
    discover_districts as vb_discover_districts,
    discover_panchayats as vb_discover_panchayats,
)
from scraper.sources.vbgramg.fetch import fetch_delayed_payment_by_block, fetch_vbgramg_panchayat_html
from scraper.sources.vbgramg.parse import parse_vbgramg_html
from scraper.validate.drift_detector import collect_drift_warnings
from scraper.validate.pii_guard import scan_for_pii
from scraper.validate.schema_check import validate_against_schema, validate_data_directory

logger = logging.getLogger("gkh.cli")


def cmd_sync_lgd(args: argparse.Namespace) -> int:
    counts = sync_lgd_mappings(state_lgd=args.state_lgd)
    logger.info("LGD sync completed: %s", counts)
    return 0


def cmd_validate(_args: argparse.Namespace) -> int:
    errors = validate_data_directory(DATA_DIR)
    for shard_path in sorted(DATA_DIR.glob("*/*/*.json")):
        if shard_path.parts[-3] in {"index", "works"}:
            continue
        import json

        payload = json.loads(shard_path.read_text(encoding="utf-8"))
        for v in scan_for_pii(payload):
            errors.append(f"PII violation in {shard_path}: {v}")
    if errors:
        for err in errors:
            logger.error(err)
        return 1
    logger.info("All shards and indexes validated with zero schema or PII errors.")
    return 0


def cmd_rebuild_indexes(_args: argparse.Namespace) -> int:
    counts = rebuild_indexes(DATA_DIR)
    fresh_path = rebuild_freshness(DATA_DIR)
    logger.info("Rebuilt indexes (%s) and freshness (%s)", counts, fresh_path)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    t0 = time.monotonic()
    report = RunReport(startedAt=now_ist_iso(), stateLgd=args.state_lgd)
    maps = load_lgd_maps()

    state_row = next((s for s in maps.states if s.lgd == args.state_lgd), None)
    if state_row is None or not state_row.portal_state_code:
        raise SystemExit(f"State LGD {args.state_lgd} missing portal_state_code in mappings/lgd-states.csv")

    portal_state_code = state_row.portal_state_code
    state_unit = GeoUnit(lgd=state_row.lgd, nameHi=state_row.name_hi, nameEn=state_row.name_en)

    client = PoliteHttpClient(rate_limit_rps=args.rate_limit, use_cache=not args.no_cache)

    vb_state_html, vb_dists = vb_discover_districts(client, portal_state_code)
    nr_state_html, nr_dists = nrega_discover_districts(client, portal_state_code)
    nr_dist_by_name = {normalise_for_match(d.name, strip_suffixes=True): d for d in nr_dists}

    blocks_processed = 0
    for vb_dist in vb_dists:
        dist_lgd_row = resolve_district(maps, state_row.lgd, vb_dist.code, vb_dist.name)
        if dist_lgd_row is None:
            report.lgdUnmatched.append({"level": "district", "code": vb_dist.code, "name": vb_dist.name})
            continue
        if args.district_lgd and dist_lgd_row.lgd != args.district_lgd:
            continue

        dist_unit = GeoUnit(lgd=dist_lgd_row.lgd, nameHi=dist_lgd_row.name_hi, nameEn=dist_lgd_row.name_en)
        vb_dist_html, vb_blks = vb_discover_blocks(client, vb_state_html, vb_dist.code)

        nr_dist = nr_dist_by_name.get(normalise_for_match(vb_dist.name, strip_suffixes=True))
        nr_dist_html = None
        nr_blk_by_name = {}
        if nr_dist:
            nr_dist_html, nr_blks = nrega_discover_blocks(client, nr_state_html, nr_dist.code)
            nr_blk_by_name = {normalise_for_match(b.name, strip_suffixes=True): b for b in nr_blks}

        for vb_blk in vb_blks:
            if args.max_blocks and blocks_processed >= args.max_blocks:
                break

            blk_lgd_row = resolve_block(maps, dist_lgd_row.lgd, vb_blk.code, vb_blk.name)
            if blk_lgd_row is None:
                report.lgdUnmatched.append({"level": "block", "code": vb_blk.code, "name": vb_blk.name})
                continue
            if args.block_lgd and blk_lgd_row.lgd != args.block_lgd:
                continue

            blocks_processed += 1
            report.blocksAttempted += 1
            blk_unit = GeoUnit(lgd=blk_lgd_row.lgd, nameHi=blk_lgd_row.name_hi, nameEn=blk_lgd_row.name_en)
            logger.info("Scraping block %s (%s) in %s", blk_unit.nameEn, blk_unit.lgd, dist_unit.nameEn)

            try:
                vb_blk_html, vb_pans = vb_discover_panchayats(
                    client,
                    vb_dist_html,
                    state_code=vb_dist.code[:2],
                    state_name=state_row.name_en,
                    district_code=vb_dist.code,
                    district_name=vb_dist.name,
                    block_code=vb_blk.code,
                    block_name=vb_blk.name,
                )

                nr_blk = nr_blk_by_name.get(normalise_for_match(vb_blk.name, strip_suffixes=True))
                nr_blk_html = None
                nr_pan_by_code = {}
                if nr_blk and nr_dist_html and nr_dist:
                    nr_blk_html, nr_pans = nrega_discover_panchayats(
                        client,
                        nr_dist_html,
                        state_code=nr_dist.code[:2],
                        state_name=state_row.name_en,
                        district_code=nr_dist.code,
                        district_name=nr_dist.name,
                        block_code=nr_blk.code,
                        block_name=nr_blk.name,
                    )
                    nr_pan_by_code = {p.panchayat_code: p for p in nr_pans}

                delayed_map = fetch_delayed_payment_by_block(
                    client, state_row.name_en, vb_dist.name, vb_blk.name
                )

                panchayat_entries = []
                pans_to_process = (
                    vb_pans[: args.max_panchayats] if args.max_panchayats else vb_pans
                )
                for pan in pans_to_process:
                    lgd_pan = resolve_panchayat(maps, blk_lgd_row.lgd, pan.panchayat_code, pan.panchayat_name)
                    if lgd_pan is None:
                        report.lgdUnmatched.append(
                            {
                                "level": "panchayat",
                                "blockLgd": blk_lgd_row.lgd,
                                "code": pan.panchayat_code,
                                "name": pan.panchayat_name,
                            }
                        )
                        continue

                    vb_html = fetch_vbgramg_panchayat_html(client, vb_blk_html, pan.panchayat_code)
                    vb_rep = parse_vbgramg_html(vb_html)
                    report.schemaDriftWarnings.extend(collect_drift_warnings(vb_rep, pan.panchayat_code))

                    nr_rep = None
                    nr_code = None
                    if nr_blk_html and pan.panchayat_code in nr_pan_by_code:
                        nr_code = pan.panchayat_code
                        nr_html = fetch_nrega_panchayat_html(client, nr_blk_html, nr_code)
                        nr_rep = parse_nrega_legacy_html(nr_html)
                        report.schemaDriftWarnings.extend(collect_drift_warnings(nr_rep, nr_code))

                    name_hi = lgd_pan.name_hi
                    if not is_devanagari(name_hi) and is_devanagari(pan.panchayat_name):
                        name_hi = clean_display_name(pan.panchayat_name)

                    pending_lakh = delayed_map.get(normalise_for_match(lgd_pan.name_en)) or delayed_map.get(
                        normalise_for_match(pan.panchayat_name)
                    )

                    entry = build_panchayat_entry(
                        lgd=lgd_pan.lgd,
                        name_hi=name_hi,
                        name_en=lgd_pan.name_en,
                        vbgramg_code=pan.panchayat_code,
                        nrega_code=nr_code,
                        vbgramg_report=vb_rep,
                        nrega_report=nr_rep,
                        pending_wages_lakh=pending_lakh,
                    )
                    panchayat_entries.append(entry)
                    report.panchayatsParsed += 1

                if not panchayat_entries:
                    raise RuntimeError(f"Zero mapped panchayats produced for block {blk_unit.lgd}")

                shard = build_block_shard(
                    state=state_unit,
                    district=dist_unit,
                    block=blk_unit,
                    panchayats=panchayat_entries,
                )
                payload = shard.model_dump(by_alias=True)
                schema_errs = validate_against_schema(payload, "block-shard.schema.json")
                pii_errs = scan_for_pii(payload)
                if schema_errs or pii_errs:
                    raise ValueError(f"Validation failed: {schema_errs + pii_errs}")

                write_block_shard(shard, DATA_DIR)
                report.blocksSucceeded += 1
            except Exception as exc:
                logger.exception("Block %s failed: %s", blk_unit.lgd, exc)
                report.blocksFailed += 1
                report.failedUnits.append({"blockLgd": blk_unit.lgd, "error": str(exc)})

        if args.max_blocks and blocks_processed >= args.max_blocks:
            break

    rebuild_indexes(DATA_DIR)
    rebuild_freshness(DATA_DIR)

    report.finishedAt = now_ist_iso()
    report.durationSeconds = round(time.monotonic() - t0, 2)
    report.write(DATA_DIR)
    if report.schemaDriftWarnings:
        notify_schema_drift(report.schemaDriftWarnings, report.finishedAt)

    logger.info(
        "Run finished: %d/%d blocks succeeded, %d panchayats parsed in %.2fs",
        report.blocksSucceeded,
        report.blocksAttempted,
        report.panchayatsParsed,
        report.durationSeconds,
    )
    return 0 if report.blocksSucceeded > 0 and report.blocksFailed == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gkh-data", description="Gaon Ka Hisaab data pipeline")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    p_sync = sub.add_parser("sync-lgd", help="Download LGD Parquet mappings into mappings/*.csv")
    p_sync.add_argument("--state-lgd", default="8")
    p_sync.set_defaults(func=cmd_sync_lgd)

    p_run = sub.add_parser("run", help="Run scraper and build JSON shards")
    p_run.add_argument("--state-lgd", default="8")
    p_run.add_argument("--district-lgd", default=None)
    p_run.add_argument("--block-lgd", default=None)
    p_run.add_argument("--max-blocks", type=int, default=None)
    p_run.add_argument("--max-panchayats", type=int, default=None)
    p_run.add_argument("--rate-limit", type=float, default=DEFAULT_RATE_LIMIT_RPS)
    p_run.add_argument("--no-cache", action="store_true")
    p_run.set_defaults(func=cmd_run)

    p_val = sub.add_parser("validate", help="Validate shards and indexes against JSON schemas and PII guard")
    p_val.set_defaults(func=cmd_validate)

    p_idx = sub.add_parser("rebuild-indexes", help="Rebuild index/*.json and freshness.json from shards")
    p_idx.set_defaults(func=cmd_rebuild_indexes)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(verbose=args.verbose)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
