"""Geography models and LGD lookup structures."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class GeoUnit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lgd: str
    nameHi: str
    nameEn: str


class LgdPanchayatRow(BaseModel):
    lgd: str
    block_lgd: str
    district_lgd: str
    state_lgd: str
    name_en: str
    name_hi: str


class LgdBlockRow(BaseModel):
    lgd: str
    district_lgd: str
    state_lgd: str
    name_en: str
    name_hi: str


class LgdDistrictRow(BaseModel):
    lgd: str
    state_lgd: str
    name_en: str
    name_hi: str


class LgdStateRow(BaseModel):
    lgd: str
    name_en: str
    name_hi: str
    portal_state_code: str = ""


class LgdMaps(BaseModel):
    states: list[LgdStateRow]
    districts: list[LgdDistrictRow]
    blocks: list[LgdBlockRow]
    panchayats: list[LgdPanchayatRow]
    overrides: dict[tuple[str, str], str] = {}
