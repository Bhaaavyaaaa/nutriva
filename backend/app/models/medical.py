"""
Medical report models (spec §8, §31).

MedicalReport holds the uploaded file's metadata + extracted raw text.
HealthFinding is one structured marker (e.g. HbA1c = 7.2%) parsed from it,
with a deterministic status (low/normal/high) vs a reference range.

We deliberately do NOT store the PDF bytes long-term in the DB for the
prototype - we extract text on upload and keep that. Real medical data should
not be uploaded (enforced by UI copy + README).
"""

from __future__ import annotations

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin


class MedicalReport(Base, TimestampMixin):
    __tablename__ = "medical_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    filename: Mapped[str] = mapped_column(String(255))
    extracted_text: Mapped[str] = mapped_column(Text, default="")
    # Short natural-language summary (from AI when available, else rule-based).
    summary: Mapped[str] = mapped_column(Text, default="")
    ai_generated_summary: Mapped[bool] = mapped_column(default=False)
    # How the text was read: "text" (digital PDF) or "ocr" (scan / photo).
    extraction_method: Mapped[str | None] = mapped_column(String(24), nullable=True)
    # JSON list of values on the report that NUTRIVA doesn't analyse.
    other_values_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    findings: Mapped[list["HealthFinding"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )
    concerns: Mapped[list["ReportConcern"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )


class HealthFinding(Base, TimestampMixin):
    __tablename__ = "health_findings"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("medical_reports.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    marker_key: Mapped[str] = mapped_column(String(40))   # e.g. "hba1c"
    label: Mapped[str] = mapped_column(String(80))        # e.g. "HbA1c"
    value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(24), default="")
    status: Mapped[str] = mapped_column(String(16), default="normal")  # low|normal|high
    nutrition_implication: Mapped[str] = mapped_column(Text, default="")
    # Reference interval used for the status (the lab's own when printed).
    ref_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    ref_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    range_source: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # True when the user corrected a value the reader got wrong.
    edited: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)

    report: Mapped["MedicalReport"] = relationship(back_populates="findings")


class ReportConcern(Base, TimestampMixin):
    """A nutrition concern suggested by a report's out-of-range values.

    `included` is the user's choice: only included concerns change the plan.
    """

    __tablename__ = "report_concerns"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("medical_reports.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    concern_key: Mapped[str] = mapped_column(String(40))
    triggered_by: Mapped[str] = mapped_column(Text, default="")  # newline-joined labels
    included: Mapped[bool] = mapped_column(Boolean, default=False)

    report: Mapped["MedicalReport"] = relationship(back_populates="concerns")
