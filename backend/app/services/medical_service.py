"""Medical report service: read, parse, persist, suggest concerns, let the user decide."""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engines.health_analysis import (
    METHOD_OCR_UNAVAILABLE,
    METHOD_UNREADABLE,
    build_finding,
    detect_concerns,
    extract_text,
    other_values,
    parse_markers,
    rule_based_summary,
)
from app.models.medical import HealthFinding, MedicalReport, ReportConcern
from app.models.user import User
from app.rules.markers import MARKERS
from app.rules.report_concerns import CONCERNS
from app.services import ai_service


class UnreadableReport(ValueError):
    """The file could not be opened or read at all."""


def process_upload(db: Session, user: User, filename: str, data: bytes) -> MedicalReport:
    text, method = extract_text(data)
    if method == METHOD_UNREADABLE and not text:
        raise UnreadableReport("This file couldn't be read. Is it a valid PDF or image?")
    parsed = parse_markers(text)
    others = other_values(text, parsed)

    # Deterministic summary first; AI may improve the wording (never the numbers).
    base_summary = rule_based_summary(parsed, method)
    findings_dicts = [
        {"label": p.label, "value": p.value, "unit": p.unit, "status": p.status}
        for p in parsed
    ]
    summary, ai_used = ai_service.summarize_report(findings_dicts, base_summary)

    report = MedicalReport(
        user_id=user.id,
        filename=filename,
        extracted_text=text[:20000],  # cap stored text
        summary=summary,
        ai_generated_summary=ai_used,
        extraction_method=method,
        other_values_json=json.dumps([o.__dict__ for o in others]),
    )
    db.add(report)
    db.flush()  # get report.id

    for p in parsed:
        db.add(HealthFinding(
            report_id=report.id, user_id=user.id, marker_key=p.marker_key,
            label=p.label, value=p.value, unit=p.unit, status=p.status,
            nutrition_implication=p.nutrition_implication,
            ref_low=p.ref_low, ref_high=p.ref_high, range_source=p.range_source,
            edited=False,
        ))
    db.flush()
    _sync_concerns(db, report)
    db.commit()
    db.refresh(report)
    return report


def _sync_concerns(db: Session, report: MedicalReport) -> None:
    """(Re)build the report's concern list from its findings.

    The user's ticks are kept for concerns that still apply; a concern whose
    values are now normal (e.g. after the user corrected a misread value) is
    removed, so it can no longer change the plan.
    """
    db.flush()
    db.refresh(report)
    previous = {c.concern_key: c for c in report.concerns}
    hits = {h.key: h for h in detect_concerns(report.findings)}
    for key, row in previous.items():
        if key not in hits:
            db.delete(row)
    for key, hit in hits.items():
        row = previous.get(key)
        if row is None:
            db.add(ReportConcern(
                report_id=report.id, user_id=report.user_id, concern_key=key,
                triggered_by="\n".join(hit.triggered_by), included=False,
            ))
        else:
            row.triggered_by = "\n".join(hit.triggered_by)
    db.flush()


def list_reports(db: Session, user: User) -> list[MedicalReport]:
    return list(
        db.scalars(
            select(MedicalReport)
            .where(MedicalReport.user_id == user.id)
            .order_by(MedicalReport.created_at.desc(), MedicalReport.id.desc())
        )
    )


def get_report(db: Session, user: User, report_id: int) -> MedicalReport | None:
    return db.scalar(
        select(MedicalReport).where(
            MedicalReport.id == report_id, MedicalReport.user_id == user.id
        )
    )


def delete_report(db: Session, user: User, report_id: int) -> bool:
    report = get_report(db, user, report_id)
    if report is None:
        return False
    db.delete(report)  # cascades to findings + concerns -> plan stops using them
    db.commit()
    return True


def set_included(db: Session, user: User, report_id: int, keys: list[str]) -> MedicalReport | None:
    """Save which concerns the user ticked "Include in my meal plan".

    Only concerns that change food can be included; info-only ones are ignored.
    """
    report = get_report(db, user, report_id)
    if report is None:
        return None
    wanted = set(keys)
    for c in report.concerns:
        rule = CONCERNS.get(c.concern_key)
        c.included = bool(rule and rule.adjustable and c.concern_key in wanted)
    db.commit()
    db.refresh(report)
    return report


def edit_finding(
    db: Session, user: User, report_id: int, finding_id: int, value: float
) -> MedicalReport | None:
    """Correct a value the reader got wrong; status and concerns are recomputed."""
    report = get_report(db, user, report_id)
    if report is None:
        return None
    f = next((x for x in report.findings if x.id == finding_id), None)
    marker = MARKERS.get(f.marker_key) if f else None
    if f is None or marker is None:
        return None
    lo, hi = f.ref_low, f.ref_high
    source = f.range_source or "default"
    updated = build_finding(marker, value, lo, hi, source)
    f.value = value
    f.status = updated.status
    f.nutrition_implication = updated.nutrition_implication
    f.edited = True
    _sync_concerns(db, report)
    db.commit()
    db.refresh(report)
    return report


def included_concern_keys(db: Session, user: User) -> list[str]:
    """Concern keys the user chose to include, across all their reports."""
    return sorted(set(db.scalars(
        select(ReportConcern.concern_key).where(
            ReportConcern.user_id == user.id, ReportConcern.included.is_(True)
        )
    )))


def latest_findings(db: Session, user: User) -> list[HealthFinding]:
    """Findings from the user's most recent report."""
    reports = list_reports(db, user)
    return list(reports[0].findings) if reports else []


def other_values_of(report: MedicalReport) -> list[dict]:
    try:
        return json.loads(report.other_values_json or "[]")
    except ValueError:
        return []


__all__ = [
    "METHOD_OCR_UNAVAILABLE", "UnreadableReport", "process_upload", "list_reports",
    "get_report", "delete_report", "set_included", "edit_finding",
    "included_concern_keys", "latest_findings", "other_values_of",
]
