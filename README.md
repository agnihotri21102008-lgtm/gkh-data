# Gaon Ka Hisaab — Data Pipeline (`gkh-data`)

Automated, verifiable civic data pipeline for **Gaon Ka Hisaab**. Scrapes public, captcha-free Gram Panchayat and Block summaries from official Ministry of Rural Development portals (`vbgramgrep.dord.gov.in` for VB-G RAM G from 1 July 2026 onward, and `mnregaweb2.dord.gov.in` for legacy MGNREGA up to June 2026 and 5 prior financial years), normalises units and eras, maps geographies to official Local Government Directory (LGD) codes, validates JSON Schemas and PII guards, and publishes static block-level JSON shards.

## Quick start (Codespaces / Python 3.12+)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run unit & schema tests offline against saved HTML fixtures
pytest

# Sync official LGD directory mappings for pilot state (Rajasthan = LGD 8)
python -m scraper.cli sync-lgd --state-lgd 8

# Run scraper for Ajmer district blocks (or full state)
python -m scraper.cli run --state-lgd 8 --district-lgd 86 --max-blocks 12
```

## Architecture & Ethics
- **No captcha bypassing:** Only captcha-free public citizen reports (`At_a_glance.aspx`, `all_lvl_details_new.aspx`, `delayed_payment.aspx`) are accessed.
- **No PII:** Zero worker names, job card IDs, or bank/Aadhaar fields are stored or emitted.
- **Honest missingness:** Unavailable fields emit `{"v": null, "state": "missing"}`, never `0`.
