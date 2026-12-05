"""Report analysis V2: robust parsing, OCR, concerns, and the user's include choice."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.engines.health_analysis import detect_concerns, ocr_available, parse_markers
from app.engines.food_repository import load_foods
from tests.conftest import register

SAMPLES = Path(__file__).resolve().parent.parent / "sample_data"
GLUTEN_IDS = {f.id for f in load_foods() if "wheat_gluten" in f.allergens}
PROFILE = {
    "age": 25, "sex": "female", "height_cm": 160, "weight_kg": 55,
    "goal": "maintain", "activity_level": "light",
    "dietary_preference": "vegetarian", "conditions": [], "allergies": [],
    "meals_per_day": 4,
}


def _user(client, email="r@example.com"):
    h = {"Authorization": f"Bearer {register(client, email=email).json()['access_token']}"}
    client.put("/api/profile", json=PROFILE, headers=h)
    return h


def _upload(client, h, name):
    data = (SAMPLES / name).read_bytes()
    r = client.post("/api/medical-reports/upload",
                    files={"file": (name, data, "application/pdf")}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def _values(text):
    return {f.marker_key: (f.value, f.status) for f in parse_markers(text)}


# --- Parsing ------------------------------------------------------------------ #
def test_glycated_hemoglobin_is_hba1c_not_hemoglobin():
    v = _values("Glycated Hemoglobin (HbA1c)   7.4 %   4.0 - 5.7")
    assert v == {"hba1c": (7.4, "high")}          # used to read 1.0 for both


def test_parenthesised_notes_are_skipped():
    assert _values("Vitamin D (25-OH) 18 ng/mL 30-100")["vitamin_d"] == (18.0, "low")


def test_labs_own_reference_range_is_used():
    # 13.5 is normal by the lab's 13-17 range
    f = parse_markers("Hemoglobin 13.5 g/dL 13.0 - 17.0")[0]
    assert (f.ref_low, f.ref_high, f.range_source) == (13.0, 17.0, "report")
    # "< 4.00" style ranges
    f = parse_markers("TISSUE TRANSGLUTAMINASE (tTG) ANTIBODY, 76.40 U/mL <4.00")[0]
    assert (f.marker_key, f.value, f.status, f.ref_high) == ("ttg_iga", 76.4, "high", 4.0)


def test_lookalike_tests_are_not_confused():
    v = _values("VLDL Cholesterol 39 mg/dL\nTotal Iron Binding Capacity 450\n"
                "Non-HDL Cholesterol 170\nTotal Cholesterol/HDL Ratio 5.1")
    assert v == {}


def test_concerns_group_related_values():
    hits = detect_concerns(parse_markers("HbA1c 7.1 %\nFasting glucose 130 mg/dL"))
    assert [(h.key, h.triggered_by) for h in hits] == [("blood_sugar", ["HbA1c", "Fasting glucose"])]


# --- Upload + concerns ----------------------------------------------------------- #
def test_full_panel_lists_values_concerns_and_other_values(client):
    h = _user(client)
    rep = _upload(client, h, "sample_report_full_panel.pdf")
    assert rep["extraction_method"] == "text"
    assert len(rep["findings"]) >= 12
    keys = {c["key"] for c in rep["concerns"]}
    assert {"blood_sugar", "low_iron", "high_lipids", "low_vitamin_d", "low_b12"} <= keys
    assert all(not c["included"] for c in rep["concerns"])   # nothing applied yet
    assert any(o["name"] == "Platelet Count" for o in rep["other_values"])


def test_nothing_changes_until_the_user_ticks(client):
    h = _user(client)
    _upload(client, h, "sample_report_diabetes.pdf")
    recs = client.get("/api/nutrition/recommendations", headers=h).json()
    assert recs["considered_conditions"] == []


def test_ticked_concern_changes_engines_and_untick_reverts(client):
    h = _user(client)
    rep = _upload(client, h, "sample_report_diabetes.pdf")
    r = client.put(f"/api/medical-reports/{rep['id']}/concerns",
                   json={"included": ["blood_sugar"]}, headers=h).json()
    assert next(c for c in r["concerns"] if c["key"] == "blood_sugar")["included"]
    recs = client.get("/api/nutrition/recommendations", headers=h).json()
    assert "diabetes" in recs["considered_conditions"]
    # The user's own profile is NOT rewritten - the report adds on top.
    assert client.get("/api/profile", headers=h).json()["conditions"] == []
    client.put(f"/api/medical-reports/{rep['id']}/concerns", json={"included": []}, headers=h)
    recs = client.get("/api/nutrition/recommendations", headers=h).json()
    assert recs["considered_conditions"] == []


def test_gluten_concern_is_a_hard_filter_everywhere(client):
    h = _user(client)
    rep = _upload(client, h, "sample_report_full_panel.pdf")
    text_pdf = _make_pdf("TISSUE TRANSGLUTAMINASE (tTG) ANTIBODY, IgA   76.40   U/mL   <4.00")
    r = client.post("/api/medical-reports/upload",
                    files={"file": ("ttg.pdf", text_pdf, "application/pdf")}, headers=h).json()
    gluten = next(c for c in r["concerns"] if c["key"] == "gluten_reaction")
    assert "doctor" in gluten["warning"].lower()       # safety note is present
    client.put(f"/api/medical-reports/{r['id']}/concerns",
               json={"included": ["gluten_reaction"]}, headers=h)
    foods = {f["id"] for f in client.get("/api/nutrition/foods", headers=h).json()}
    assert not foods & GLUTEN_IDS
    plan = client.post("/api/meal-plan/generate", json={"meal_count": 4}, headers=h).json()
    planned = {i["food_id"] for m in plan["meals"] for i in m["items"]}
    assert not planned & GLUTEN_IDS
    assert any("gluten" in a.lower() for a in plan["adaptations"])
    assert rep["id"] != r["id"]


def test_info_only_concern_cannot_change_the_plan(client):
    h = _user(client)
    r = client.post("/api/medical-reports/upload",
                    files={"file": ("t.pdf", _make_pdf("TSH 7.9 uIU/mL 0.4 - 4.2"), "application/pdf")},
                    headers=h).json()
    thyroid = next(c for c in r["concerns"] if c["key"] == "thyroid")
    assert thyroid["adjustable"] is False
    r = client.put(f"/api/medical-reports/{r['id']}/concerns",
                   json={"included": ["thyroid"]}, headers=h).json()
    assert next(c for c in r["concerns"] if c["key"] == "thyroid")["included"] is False


def test_correcting_a_misread_value_updates_status_and_concerns(client):
    h = _user(client)
    rep = _upload(client, h, "sample_report_anemia.pdf")
    hb = next(f for f in rep["findings"] if f["marker_key"] == "hemoglobin")
    client.put(f"/api/medical-reports/{rep['id']}/concerns", json={"included": ["low_iron"]}, headers=h)
    r = client.patch(f"/api/medical-reports/{rep['id']}/findings/{hb['id']}",
                     json={"value": 13.4}, headers=h).json()
    hb2 = next(f for f in r["findings"] if f["marker_key"] == "hemoglobin")
    assert hb2["status"] == "normal" and hb2["edited"]
    assert "low_iron" not in {c["key"] for c in r["concerns"]}
    recs = client.get("/api/nutrition/recommendations", headers=h).json()
    assert "anemia" not in recs["considered_conditions"]


def test_deleting_a_report_removes_its_effect(client):
    h = _user(client)
    rep = _upload(client, h, "sample_report_diabetes.pdf")
    client.put(f"/api/medical-reports/{rep['id']}/concerns", json={"included": ["blood_sugar"]}, headers=h)
    assert client.delete(f"/api/medical-reports/{rep['id']}", headers=h).status_code == 204
    recs = client.get("/api/nutrition/recommendations", headers=h).json()
    assert recs["considered_conditions"] == []


def test_reports_are_private(client):
    ha = _user(client, "a@example.com")
    hb = _user(client, "b@example.com")
    rep = _upload(client, ha, "sample_report_diabetes.pdf")
    assert client.get(f"/api/medical-reports/{rep['id']}", headers=hb).status_code == 404
    assert client.put(f"/api/medical-reports/{rep['id']}/concerns",
                      json={"included": ["blood_sugar"]}, headers=hb).status_code == 404


def test_fake_pdf_is_rejected(client):
    h = _user(client)
    r = client.post("/api/medical-reports/upload",
                    files={"file": ("x.pdf", b"not a pdf at all", "application/pdf")}, headers=h)
    assert r.status_code == 400


@pytest.mark.skipif(not ocr_available(), reason="OCR package not installed")
def test_scanned_report_is_read_with_ocr(client):
    h = _user(client)
    rep = _upload(client, h, "sample_report_gluten_scanned.pdf")
    assert rep["extraction_method"] == "ocr"
    ttg = next(f for f in rep["findings"] if f["marker_key"] == "ttg_iga")
    assert ttg["value"] == 76.4 and ttg["status"] == "high"
    assert "gluten_reaction" in {c["key"] for c in rep["concerns"]}


def _make_pdf(line: str) -> bytes:
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((40, 60), "Synthetic test report - not real data", fontsize=10)
    page.insert_text((40, 80), line, fontsize=10)
    return doc.tobytes()


# --- Realistic demo report (column-style PDF + tilted phone photo) ------------ #
_EXPECTED_DEMO = {
    "hba1c": 6.4, "fasting_glucose": 118, "pp_glucose": 176, "hemoglobin": 10.8,
    "ferritin": 9.2, "total_cholesterol": 228, "ldl": 149, "hdl": 36,
    "triglycerides": 212, "creatinine": 0.9, "uric_acid": 7.9, "vitamin_d": 12.6,
    "vitamin_b12": 171, "tsh": 2.1, "ttg_iga": 18.5,
}


def _read_sample(name):
    from app.engines.health_analysis import extract_text

    text, method = extract_text((SAMPLES / name).read_bytes())
    return {f.marker_key: f for f in parse_markers(text)}, method


def test_column_style_pdf_keeps_each_row_and_its_lab_range():
    found, method = _read_sample("demo_lab_report.pdf")
    assert method == "text"
    assert {k: f.value for k, f in found.items()} == _EXPECTED_DEMO
    assert all(f.range_source == "report" for f in found.values())
    assert (found["hemoglobin"].ref_low, found["hemoglobin"].ref_high) == (13.0, 17.0)


@pytest.mark.skipif(not ocr_available(), reason="OCR package not installed")
def test_tilted_phone_photo_is_read_correctly():
    found, method = _read_sample("demo_lab_report_photo.jpg")
    assert method == "ocr"
    assert {k: f.value for k, f in found.items()} == _EXPECTED_DEMO
