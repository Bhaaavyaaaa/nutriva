"""Medical report routes: upload (PDF or photo), list, detail, decide, correct, delete."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.engines.health_analysis import is_image, is_pdf
from app.models.user import User
from app.rules.report_concerns import CONCERNS
from app.schemas.medical import (
    ConcernOut,
    EditFindingIn,
    FindingOut,
    IncludeConcernsIn,
    OtherValueOut,
    ReportDetail,
    ReportSummary,
)
from app.services import medical_service

router = APIRouter(prefix="/medical-reports", tags=["medical"])

_MAX_BYTES = 8 * 1024 * 1024  # 8 MB (phone photos are bigger than PDFs)
_ALLOWED_EXT = (".pdf", ".jpg", ".jpeg", ".png")


def _detail(report) -> ReportDetail:
    concerns = []
    for c in report.concerns:
        rule = CONCERNS.get(c.concern_key)
        if rule is None:
            continue
        concerns.append(ConcernOut(
            key=rule.key, title=rule.title, info=rule.info, diet_change=rule.diet_change,
            warning=rule.warning, adjustable=rule.adjustable, included=c.included,
            triggered_by=[t for t in c.triggered_by.split("\n") if t],
        ))
    order = list(CONCERNS)
    concerns.sort(key=lambda c: order.index(c.key))
    return ReportDetail(
        id=report.id,
        filename=report.filename,
        summary=report.summary,
        ai_generated_summary=report.ai_generated_summary,
        created_at=report.created_at,
        extraction_method=report.extraction_method,
        findings=[FindingOut.model_validate(f) for f in report.findings],
        concerns=concerns,
        other_values=[OtherValueOut(**o) for o in medical_service.other_values_of(report)],
    )


# Plain `def` (not async): OCR is CPU-heavy, so FastAPI runs it in a worker
# thread instead of blocking every other request.
@router.post("/upload", response_model=ReportDetail, status_code=status.HTTP_201_CREATED)
def upload_report(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportDetail:
    name = (file.filename or "report").strip()
    if not name.lower().endswith(_ALLOWED_EXT):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a PDF or a photo (JPG/PNG) of the report.",
        )
    data = file.file.read(_MAX_BYTES + 1)
    if len(data) > _MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File too large (max 8 MB).",
        )
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file.")
    # Check the actual bytes, not just the extension.
    if not (is_pdf(data) or is_image(data)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This file isn't a valid PDF or image.",
        )
    try:
        report = medical_service.process_upload(db, current_user, name, data)
    except medical_service.UnreadableReport as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return _detail(report)


@router.get("", response_model=list[ReportSummary])
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReportSummary]:
    return [
        ReportSummary.model_validate(r)
        for r in medical_service.list_reports(db, current_user)
    ]


@router.get("/{report_id}", response_model=ReportDetail)
def get_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportDetail:
    report = medical_service.get_report(db, current_user, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return _detail(report)


@router.put("/{report_id}/concerns", response_model=ReportDetail)
def include_concerns(
    report_id: int,
    payload: IncludeConcernsIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportDetail:
    """Save the user's ticks: which concerns may change the meal plan."""
    report = medical_service.set_included(db, current_user, report_id, payload.included)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return _detail(report)


@router.patch("/{report_id}/findings/{finding_id}", response_model=ReportDetail)
def edit_finding(
    report_id: int,
    finding_id: int,
    payload: EditFindingIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportDetail:
    """Correct a value the reader got wrong (OCR can misread a digit)."""
    report = medical_service.edit_finding(db, current_user, report_id, finding_id, payload.value)
    if report is None:
        raise HTTPException(status_code=404, detail="Report or value not found.")
    return _detail(report)


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not medical_service.delete_report(db, current_user, report_id):
        raise HTTPException(status_code=404, detail="Report not found.")
