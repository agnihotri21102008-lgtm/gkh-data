"""Block shard Pydantic models."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from scraper.models.geography import GeoUnit
from scraper.models.metrics import MetricsSet


class SourceIds(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vbgramg: str | None = None
    nrega: str | None = None


class PeriodEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheme: Literal["MGNREGA", "VBGRAMG"]
    from_: str = Field(alias="from")
    to: str
    guaranteedDays: Literal[100, 125]
    asOf: str
    metrics: MetricsSet

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class YearEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fy: str
    periods: list[PeriodEntry]


class PanchayatEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lgd: str
    nameHi: str
    nameEn: str
    sourceIds: SourceIds
    years: list[YearEntry]


class BlockShard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schemaVersion: int = 1
    block: GeoUnit
    district: GeoUnit
    state: GeoUnit
    generatedAt: str
    panchayats: list[PanchayatEntry]
