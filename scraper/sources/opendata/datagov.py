"""Compatibility re-export for open data / LGD helpers."""

from scraper.sources.opendata import fetch_datagov_resource, sync_lgd_mappings

__all__ = ["sync_lgd_mappings", "fetch_datagov_resource"]
