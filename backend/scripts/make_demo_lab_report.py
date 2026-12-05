"""Build a realistic-looking but SYNTHETIC lab report for demos (no real patient).

    python scripts/make_demo_lab_report.py

Writes to sample_data/:
  - demo_lab_report.pdf        digital PDF (text layer, read directly)
  - demo_lab_report_photo.jpg  the same report as a slightly tilted "phone photo"
                               (no text layer -> exercises OCR)

The lab, doctor and patient are invented, and every page is marked as a
synthetic sample. Values are chosen to trigger several NUTRIVA concerns
(blood sugar, low iron, lipids, vitamin D, B12, uric acid, gluten screening)
while keeping thyroid and kidney values normal.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parent.parent / "sample_data"
PDF = OUT / "demo_lab_report.pdf"
JPG = OUT / "demo_lab_report_photo.jpg"

LAB = "SUNRISE DIAGNOSTIC CENTRE"
TEAL = colors.HexColor("#0f766e")
GREY = colors.HexColor("#555555")

# (section, [(test, result, unit, reference, flag)])
SECTIONS = [
    ("COMPLETE BLOOD COUNT", [
        ("Hemoglobin", "10.8", "g/dL", "13.0 - 17.0", "L"),
        ("Total Leucocyte Count", "7.4", "10^3/uL", "4.0 - 10.0", ""),
        ("Platelet Count", "236", "10^3/uL", "150 - 410", ""),
        ("MCV", "72", "fL", "83 - 101", "L"),
        ("Serum Ferritin", "9.2", "ng/mL", "30 - 400", "L"),
    ]),
    ("DIABETES PROFILE", [
        ("HbA1c", "6.4", "%", "4.0 - 5.6", "H"),
        ("Fasting Blood Sugar", "118", "mg/dL", "70 - 100", "H"),
        ("Glucose PP (2 hrs)", "176", "mg/dL", "< 140", "H"),
    ]),
    ("LIPID PROFILE", [
        ("Total Cholesterol", "228", "mg/dL", "< 200", "H"),
        ("Triglycerides", "212", "mg/dL", "< 150", "H"),
        ("HDL Cholesterol", "36", "mg/dL", "> 40", "L"),
        ("LDL Cholesterol", "149", "mg/dL", "< 100", "H"),
        ("VLDL Cholesterol", "42", "mg/dL", "< 30", "H"),
    ]),
    ("KIDNEY & THYROID", [
        ("Serum Creatinine", "0.9", "mg/dL", "0.7 - 1.3", ""),
        ("Uric Acid", "7.9", "mg/dL", "3.5 - 7.2", "H"),
        ("TSH", "2.1", "uIU/mL", "0.4 - 4.2", ""),
    ]),
    ("VITAMINS", [
        ("Vitamin D (25-OH)", "12.6", "ng/mL", "30 - 100", "L"),
        ("Vitamin B12", "171", "pg/mL", "211 - 911", "L"),
    ]),
    ("IMMUNOLOGY", [
        ("Tissue Transglutaminase IgA (tTG)", "18.5", "U/mL", "< 4.0", "H"),
    ]),
]


def build_pdf() -> None:
    c = canvas.Canvas(str(PDF), pagesize=A4)
    w, h = A4

    # Diagonal "SAMPLE" watermark
    c.saveState()
    c.setFillColor(colors.Color(0.85, 0.1, 0.1, alpha=0.08))
    c.setFont("Helvetica-Bold", 90)
    c.translate(w / 2, h / 2)
    c.rotate(35)
    c.drawCentredString(0, 0, "SAMPLE")
    c.restoreState()

    # Header band
    c.setFillColor(TEAL)
    c.rect(0, h - 28 * mm, w, 28 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(15 * mm, h - 14 * mm, LAB)
    c.setFont("Helvetica", 8.5)
    c.drawString(15 * mm, h - 20 * mm, "Fictional laboratory for academic demonstration - not a real lab")
    c.drawRightString(w - 15 * mm, h - 14 * mm, "SYNTHETIC SAMPLE REPORT")

    # Patient block
    y = h - 38 * mm
    c.setFillColor(colors.black)
    info = [
        ("Patient Name", "DEMO PATIENT (synthetic)", "Age / Sex", "34 Years / Male"),
        ("Sample ID", "SDC-000000", "Collected", "01/12/2026 08:10 AM"),
        ("Referred By", "Self", "Reported", "01/12/2026 06:30 PM"),
    ]
    for a, b, k, v in info:
        c.setFont("Helvetica-Bold", 9)
        c.drawString(15 * mm, y, a)
        c.drawString(110 * mm, y, k)
        c.setFont("Helvetica", 9)
        c.drawString(42 * mm, y, ": " + b)
        c.drawString(135 * mm, y, ": " + v)
        y -= 5.5 * mm
    c.setStrokeColor(GREY)
    c.line(15 * mm, y + 2 * mm, w - 15 * mm, y + 2 * mm)

    # Column headings
    y -= 4 * mm
    cols = [15 * mm, 92 * mm, 115 * mm, 140 * mm, 178 * mm]
    c.setFont("Helvetica-Bold", 9)
    for x, t in zip(cols, ["TEST NAME", "RESULT", "UNIT", "BIO. REF. INTERVAL", "FLAG"]):
        c.drawString(x, y, t)
    y -= 2.5 * mm
    c.line(15 * mm, y, w - 15 * mm, y)
    y -= 6 * mm

    for section, rows in SECTIONS:
        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(TEAL)
        c.drawString(15 * mm, y, section)
        c.setFillColor(colors.black)
        y -= 5.5 * mm
        for name, result, unit, ref, flag in rows:
            c.setFont("Helvetica", 9)
            c.drawString(17 * mm, y, name)
            c.setFont("Helvetica-Bold" if flag else "Helvetica", 9)
            c.drawString(cols[1], y, result)
            c.setFont("Helvetica", 9)
            c.drawString(cols[2], y, unit)
            c.drawString(cols[3], y, ref)
            if flag:
                c.setFillColor(colors.HexColor("#b91c1c"))
                c.setFont("Helvetica-Bold", 9)
                c.drawString(cols[4], y, flag)
                c.setFillColor(colors.black)
            y -= 5.2 * mm
        y -= 2.5 * mm

    # Footer notes
    y -= 2 * mm
    c.setFont("Helvetica-Oblique", 7.5)
    c.setFillColor(GREY)
    for line in [
        "L = below reference interval, H = above reference interval.",
        "tTG IgA: < 4 negative, 4 - 10 equivocal, > 10 positive. Screening test only;",
        "confirmation requires clinical evaluation while on a gluten-containing diet.",
        "This is a synthetic report generated for testing the NUTRIVA prototype. It does not",
        "belong to any real person and must not be used for any medical purpose.",
    ]:
        c.drawString(15 * mm, y, line)
        y -= 4 * mm
    c.setFont("Helvetica", 7.5)
    c.drawCentredString(w / 2, 12 * mm, "--- End of report ---   Page 1 of 1")
    c.showPage()
    c.save()


def build_photo() -> None:
    """Render the PDF to an image and make it look like a phone photo."""
    import numpy as np
    import pymupdf
    from PIL import Image, ImageEnhance, ImageFilter

    pix = pymupdf.open(PDF)[0].get_pixmap(dpi=170)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    # warm paper tint + slight tilt + soft blur + mild noise
    tint = Image.new("RGB", img.size, (250, 244, 228))
    img = Image.blend(img, tint, 0.12)
    img = img.rotate(-1.6, expand=True, fillcolor=(200, 195, 185), resample=Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    arr = np.asarray(img).astype(np.int16)
    rng = np.random.default_rng(7)
    arr = np.clip(arr + rng.normal(0, 6, arr.shape), 0, 255).astype(np.uint8)
    img = ImageEnhance.Brightness(Image.fromarray(arr)).enhance(0.97)
    img.save(JPG, quality=85)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    build_pdf()
    build_photo()
    print("Wrote", PDF.name, "and", JPG.name)
