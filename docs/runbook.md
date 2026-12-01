# Operations Runbook (`gkh-data`)

## Scheduled Weekly Run
- `.github/workflows/weekly-scrape.yml` runs every Sunday at 21:30 UTC (03:00 IST Monday, off-peak).
- Rate limit is capped at `1.0` req/s with exponential backoff (max 3 retries).
- Cached raw HTML responses live in `scraper/.cache/` during runs; historical FY periods are not re-fetched unnecessarily.

## Failure & Schema Drift Handling
- Each block is validated individually against `schemas/block-shard.schema.json` and `scraper/validate/pii_guard.py`.
- If a block fails validation or upstream portal fetch fails, the last committed good shard is preserved on disk and the error is logged in `data/run-report.json`.
- If `drift_detector.py` finds missing expected row labels in `#GridView1`, it emits `schemaDriftWarnings` in `run-report.json` and triggers `github_issue.py` (when `GITHUB_TOKEN` is present in CI) to open/update an alert issue without overwriting good shards.

## Syncing with `gkh-web`
- `.github/workflows/notify-web.yml` triggers `repository_dispatch` (`data-updated`) on `agnihotri21102008-lgtm/gkh-web` whenever `data/**` changes on `main`.
