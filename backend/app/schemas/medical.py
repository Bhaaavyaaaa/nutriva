"""Schemas for medical reports, findings and report concerns."""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    marker_key: str
    label: str
    value: float
    unit: str
    status: str
    nutrition_implication: str
    ref_low: float | None = None
    ref_high: float | None = None
    range_source: str | None = None   # "report" = the lab's printed range
    edited: bool | None = False


class ConcernOut(BaseModel):
    key: str
    title: str
    info: str
    diet_change: str
    warning: str
    adjustable: bool          # False = info only ("for your doctor")
    included: bool            # the user's choice
    triggered_by: list[str]


class OtherValueOut(BaseModel):
    name: str
    value: str
    unit: str
    reference: str


class ReportSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    summary: str
    ai_generated_summary: bool
    created_at: dt.datetime


class ReportDetail(ReportSummary):
    extraction_method: str | None = None   # "text" | "ocr" | ...
    findings: list[FindingOut]
    concerns: list[ConcernOut]
    other_values: list[OtherValueOut]


class IncludeConcernsIn(BaseModel):
    included: list[str] = Field(default_factory=list)


class EditFindingIn(BaseModel):
    value: float = Field(ge=0, le=100000)
