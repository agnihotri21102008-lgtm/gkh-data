"""Metric value and metric bundle Pydantic models."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict

MetricState = Literal["ok", "partial", "missing", "stale"]


class MetricValue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    v: int | float | None
    state: MetricState


class MetricsSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fundsAvailableLakh: MetricValue
    expenditureLakh: MetricValue
    wageExpLakh: MetricValue
    materialExpLakh: MetricValue
    jobCardHouseholds: MetricValue
    activeWorkers: MetricValue
    householdsWorked: MetricValue
    persondays: MetricValue
    avgDaysPerHousehold: MetricValue
    householdsCompletedGuarantee: MetricValue
    paymentsOnTimePct: MetricValue
    pendingWagesLakh: MetricValue
