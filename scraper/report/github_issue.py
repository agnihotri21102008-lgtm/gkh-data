"""Open a GitHub issue when HTML schema drift is detected in CI."""

from __future__ import annotations

import logging
import os
import requests

logger = logging.getLogger("gkh.report.github_issue")


def notify_schema_drift(warnings: list[str], run_date: str) -> bool:
    if not warnings:
        return False
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        logger.info("Skipping GitHub drift issue (GITHUB_TOKEN/GITHUB_REPOSITORY unset)")
        return False

    body = (
        f"Automated schema drift alert from weekly run on `{run_date}`.\n\n"
        "Affected units:\n" + "\n".join(f"- {w}" for w in warnings[:30])
    )
    resp = requests.post(
        f"https://api.github.com/repos/{repo}/issues",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        },
        json={
            "title": f"[Scraper Drift] Portal layout change detected ({run_date[:10]})",
            "body": body,
            "labels": ["schema-drift", "automated"],
        },
        timeout=20,
    )
    if resp.status_code >= 300:
        logger.warning("Failed to open GitHub issue (%s): %s", resp.status_code, resp.text[:200])
        return False
    return True
