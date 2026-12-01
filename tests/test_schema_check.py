from pathlib import Path

from scraper.build.block_shards import build_block_shard, build_panchayat_entry
from scraper.models.geography import GeoUnit
from scraper.sources.nrega_legacy.parse import parse_nrega_legacy_html
from scraper.sources.vbgramg.parse import parse_vbgramg_html
from scraper.validate.pii_guard import scan_for_pii
from scraper.validate.schema_check import validate_against_schema

VB_FIXTURE = Path(__file__).parent / "fixtures" / "vbgramg" / "panchayat_report.sample.html"
NR_FIXTURE = Path(__file__).parent / "fixtures" / "nrega_legacy" / "panchayat_report.sample.html"


def test_built_shard_matches_schema_and_pii_guard():
    vb_rep = parse_vbgramg_html(VB_FIXTURE.read_text(encoding="utf-8"))
    nr_rep = parse_nrega_legacy_html(NR_FIXTURE.read_text(encoding="utf-8"))

    entry = build_panchayat_entry(
        lgd="293961",
        name_hi="बांसेली",
        name_en="Banseli",
        vbgramg_code="2721006213",
        nrega_code="2721006213",
        vbgramg_report=vb_rep,
        nrega_report=nr_rep,
    )
    shard = build_block_shard(
        state=GeoUnit(lgd="8", nameHi="राजस्थान", nameEn="Rajasthan"),
        district=GeoUnit(lgd="86", nameHi="अजमेर", nameEn="Ajmer"),
        block=GeoUnit(lgd="7382", nameHi="अजमेर ग्रामीण", nameEn="Ajmer Rural"),
        panchayats=[entry],
        generated_at="2026-12-01T12:00:00+05:30",
    )
    payload = shard.model_dump(by_alias=True)
    assert validate_against_schema(payload, "block-shard.schema.json") == []
    assert scan_for_pii(payload) == []
