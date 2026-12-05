"""Generate SYNTHETIC sample lab reports for demos (no real patient data).

    python scripts/make_sample_reports.py

Writes into sample_data/:
  - sample_report_full_panel.pdf      digital PDF, 20+ tests (sugar, iron, lipids,
                                      vitamins, thyroid, plus CBC values NUTRIVA
                                      doesn't analyse -> "Other values")
  - sample_report_gluten_scanned.pdf  image-only PDF (like a phone scan) with a
                                      raised tTG-IgA -> demonstrates OCR + the
                                      gluten concern
"""

from __future__ import annotations

from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parent.parent / "sample_data"
HEADER = [
    "CITY DIAGNOSTICS LABORATORY",
    "Sample synthetic report - academic demo only. Not real patient data.",
    "Patient: DEMO USER (synthetic)      Age/Sex: {age}",
    "Date: 2026-11-20",
    "",
]


def _table(rows: list[tuple[str, str, str, str]]) -> list[str]:
    lines = [f"{'TEST':<34}{'RESULT':<10}{'UNIT':<12}REFERENCE"]
    for name, value, unit, ref in rows:
        lines.append(f"{name:<34}{value:<10}{unit:<12}{ref}")
    return lines


def _write_text_pdf(path: Path, lines: list[str]) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    y = 50
    for line in lines:
        page.insert_text((40, y), line, fontname="cour", fontsize=9.5)
        y += 15
    doc.save(path)


def full_panel() -> None:
    rows = [
        ("HbA1c", "6.1", "%", "4.0 - 5.6"),
        ("Fasting Blood Sugar", "108", "mg/dL", "70 - 100"),
        ("Glucose PP (2 hr)", "172", "mg/dL", "< 140"),
        ("Hemoglobin", "10.9", "g/dL", "12.0 - 15.0"),
        ("Serum Ferritin", "11", "ng/mL", "13 - 150"),
        ("Total Leucocyte Count", "7.2", "10^3/uL", "4.0 - 10.0"),
        ("Platelet Count", "245", "10^3/uL", "150 - 410"),
        ("MCV", "74", "fL", "83 - 101"),
        ("Total Cholesterol", "218", "mg/dL", "< 200"),
        ("Triglycerides", "196", "mg/dL", "< 150"),
        ("HDL Cholesterol", "38", "mg/dL", "> 40"),
        ("LDL Cholesterol", "141", "mg/dL", "< 100"),
        ("VLDL Cholesterol", "39", "mg/dL", "< 30"),
        ("Serum Creatinine", "0.8", "mg/dL", "0.6 - 1.1"),
        ("Uric Acid", "5.4", "mg/dL", "2.6 - 6.0"),
        ("Vitamin D (25-OH)", "14.2", "ng/mL", "30 - 100"),
        ("Vitamin B12", "168", "pg/mL", "211 - 911"),
        ("TSH", "2.4", "uIU/mL", "0.4 - 4.2"),
        ("SGPT (ALT)", "28", "U/L", "< 35"),
    ]
    lines = [h.format(age="31 / Female") for h in HEADER] + _table(rows) + ["", "End of report."]
    _write_text_pdf(OUT / "sample_report_full_panel.pdf", lines)


def gluten_scanned() -> None:
    rows = [("TISSUE TRANSGLUTAMINASE (tTG)", "76.40", "U/mL", "<4.00")]
    lines = [h.format(age="20 / Male") for h in HEADER] + _table(rows) + [
        "ANTIBODY, IgA, SERUM (EIA)",
        "",
        "Interpretation:  < 4 Negative   4 - 10 Equivocal   > 10 Positive",
        "",
        "End of report.",
    ]
    tmp = pymupdf.open()
    page = tmp.new_page()
    y = 50
    for line in lines:
        page.insert_text((40, y), line, fontname="cour", fontsize=10)
        y += 16
    # Rasterise -> a PDF that contains only a picture, like a scanned page.
    pix = page.get_pixmap(dpi=150)
    doc = pymupdf.open()
    img_page = doc.new_page(width=page.rect.width, height=page.rect.height)
    img_page.insert_image(img_page.rect, pixmap=pix)
    doc.save(OUT / "sample_report_gluten_scanned.pdf")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    full_panel()
    gluten_scanned()
    print("Wrote sample reports to", OUT)
