from scraper.validate.pii_guard import scan_for_pii


def test_pii_guard_allows_clean_shard():
    clean = {
        "schemaVersion": 1,
        "panchayats": [
            {"lgd": "293961", "nameHi": "बांसेली", "nameEn": "Banseli"}
        ],
    }
    assert scan_for_pii(clean) == []


def test_pii_guard_rejects_disallowed_keys_and_patterns():
    bad = {
        "workerName": "Ram",
        "nested": {"note": "RJ-21-010-001-002/45", "uid": "123456789012"},
    }
    violations = scan_for_pii(bad)
    assert len(violations) >= 3
