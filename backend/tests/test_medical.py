"""Medical report parser + upload/isolation tests."""

from __future__ import annotations

from pathlib import Path

from app.engines.health_analysis import parse_markers, rule_based_summary
from tests.conftest import register

SAMPLES = Path(__file__).resolve().parent.parent / "sample_data"


# --- Parser ----------------------------------------------------------------- #
def test_parser_reads_markers_and_statuses():
    text = """
    HbA1c            7.4    %      4.0 - 5.7
    Hemoglobin       9.8    g/dL   12 - 17
    Total cholesterol 242   mg/dL  125 - 200
    """
    findings = {f.marker_key: f for f in parse_markers(text)}
    assert findings["hba1c"].value == 7.4
    assert findings["hba1c"].status == "high"
    assert findings["hemoglobin"].status == "low"
    assert findings["total_cholesterol"].status == "high"


def test_hb_does_not_match_inside_hba1c():
    # Regression: bare "hb" must not capture the "1" inside "HbA1c".
    findings = {f.marker_key: f for f in parse_markers("HbA1c 6.0 %")}
    assert "hemoglobin" not in findings
    assert findings["hba1c"].value == 6.0


def test_summary_flags_out_of_range():
    findings = parse_markers("Hemoglobin 9.8 g/dL")
    assert "low" in rule_based_summary(findings).lower()


def test_empty_report_summary_is_safe():
    assert "no recognised" in rule_based_summary([]).lower()


# --- Upload API ------------------------------------------------------------- #
def _headers(client, email="m@example.com"):
    tok = register(client, email=email).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_upload_rejects_non_pdf(client):
    headers = _headers(client)
    resp = client.post(
        "/api/medical-reports/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        headers=headers,
    )
    assert resp.status_code == 400


def test_upload_sample_pdf_extracts_findings(client):
    headers = _headers(client)
    pdf = (SAMPLES / "sample_report_diabetes.pdf").read_bytes()
    resp = client.post(
        "/api/medical-reports/upload",
        files={"file": ("sample_report_diabetes.pdf", pdf, "application/pdf")},
        headers=headers,
    )
    assert resp.status_code == 201
    body = resp.json()
    labels = {f["label"]: f for f in body["findings"]}
    assert "HbA1c" in labels
    assert labels["HbA1c"]["status"] == "high"


def test_reports_are_isolated(client):
    ha = _headers(client, email="a@r.com")
    hb = _headers(client, email="b@r.com")
    pdf = (SAMPLES / "sample_report_anemia.pdf").read_bytes()
    client.post(
        "/api/medical-reports/upload",
        files={"file": ("r.pdf", pdf, "application/pdf")}, headers=ha,
    )
    # User B has no reports.
    assert client.get("/api/medical-reports", headers=hb).json() == []
    assert len(client.get("/api/medical-reports", headers=ha).json()) == 1
