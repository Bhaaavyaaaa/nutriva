"""
Health Analysis Engine (spec §46) - report reading + marker parsing.

Pure, deterministic steps (no AI anywhere in here):
  1. extract_text(bytes)  -> text, method   (PDF text layer, else OCR)
  2. parse_markers(text)  -> [ParsedFinding] (line-by-line, lab's own ranges)
  3. other_values(text)   -> values on the report NUTRIVA doesn't analyse
  4. detect_concerns(...) -> nutrition concerns the user may include

The AI layer only *explains* these structured findings; this engine is the
trustworthy source of every number.

Why OCR: many real reports are scans or phone photos saved as PDF - they have
no text layer at all, so text extraction returns nothing. When that happens we
render each page to an image and read it with an offline OCR model (RapidOCR /
ONNX). No API key, no data leaves the server.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

from app.rules.markers import MARKERS, Marker
from app.rules.report_concerns import CONCERNS

# A PDF with fewer characters than this on average per page is treated as a scan.
_MIN_TEXT_CHARS_PER_PAGE = 40
_MAX_OCR_PAGES = 6
_OCR_DPI = 200

METHOD_TEXT = "text"                    # digital PDF, text layer read directly
METHOD_OCR = "ocr"                      # scanned PDF / photo, read with OCR
METHOD_OCR_UNAVAILABLE = "ocr_unavailable"
METHOD_UNREADABLE = "unreadable"


@dataclass(frozen=True)
class ParsedFinding:
    marker_key: str
    label: str
    value: float
    unit: str
    status: str  # low | normal | high
    nutrition_implication: str
    ref_low: float | None = None
    ref_high: float | None = None
    range_source: str = "default"  # "report" when the lab printed its own range


@dataclass(frozen=True)
class OtherValue:
    name: str
    value: str
    unit: str
    reference: str


@dataclass
class ConcernHit:
    key: str
    triggered_by: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# 1. Extraction
# --------------------------------------------------------------------------- #
def _open_pdf(data: bytes):
    import pymupdf  # PyMuPDF

    return pymupdf.open(stream=data, filetype="pdf")


def is_pdf(data: bytes) -> bool:
    return data[:1024].lstrip().startswith(b"%PDF")


def is_image(data: bytes) -> bool:
    return data[:8] == b"\x89PNG\r\n\x1a\n" or data[:3] == b"\xff\xd8\xff"


@lru_cache(maxsize=1)
def _ocr_engine():
    """Load the OCR model once per process (it takes a few seconds)."""
    from rapidocr import RapidOCR

    return RapidOCR()


def ocr_available() -> bool:
    try:
        import rapidocr  # noqa: F401
    except ImportError:
        return False
    return True


def rows_from_boxes(items: list[tuple[list, str]]) -> str:
    """Rebuild table rows from positioned text pieces (OCR boxes or PDF words).

    `items` is [(corner_points, text)], points = [(x, y) * 4] (TL, TR, BR, BL).
    Lab reports are tables, so pieces whose centres share a baseline are
    joined left-to-right into one line ("Hemoglobin   10.8   g/dL   13.0 - 17.0").

    Phone photos are never perfectly straight: a 1-2 degree tilt is enough to
    make the RESULT column of one row line up with the NAME of the next row.
    So we first measure the tilt (median slope of the wider boxes' top edges)
    and rotate every centre back before grouping.
    """
    import math

    if not items:
        return ""
    slopes = []
    for pts, _ in items:
        (x0, y0), (x1, y1) = pts[0], pts[1]
        w, h = x1 - x0, abs(pts[3][1] - pts[0][1]) or 1
        if w > 2 * h:
            slopes.append(math.atan2(y1 - y0, x1 - x0))
    angle = sorted(slopes)[len(slopes) // 2] if slopes else 0.0
    ca, sa = math.cos(angle), math.sin(angle)

    pieces = []
    for pts, text in items:
        cx = sum(p[0] for p in pts) / 4
        cy = sum(p[1] for p in pts) / 4
        h = max(abs(pts[3][1] - pts[0][1]), abs(pts[2][1] - pts[1][1]), 1)
        x_r = ca * cx + sa * cy        # de-rotated coordinates
        y_r = -sa * cx + ca * cy
        w = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
        pieces.append((y_r, x_r - w / 2, x_r + w / 2, h, text))
    pieces.sort()

    lines: list[list] = []   # [y_centre, height, [(x_left, x_right, text)]]
    for y, xl, xr, h, text in pieces:
        if lines and abs(lines[-1][0] - y) < max(min(h, lines[-1][1]), 4) * 0.55:
            lines[-1][2].append((xl, xr, text))
        else:
            lines.append([y, h, [(xl, xr, text)]])

    out = []
    for _, h, row in lines:
        row.sort()
        line, prev_right = "", None
        for xl, xr, text in row:
            if prev_right is None:
                line = text
            else:  # small gap = same phrase, big gap = next table column
                line += (" " if xl - prev_right < h * 0.8 else "   ") + text
            prev_right = xr
        out.append(line)
    return "\n".join(out)


def _ocr_image(rgb) -> str:
    """OCR one image (numpy HxWx3) and rebuild the text as table rows."""
    result = _ocr_engine()(rgb)
    if result is None or result.boxes is None:
        return ""
    items = [([tuple(pt) for pt in box], txt) for box, txt in zip(result.boxes, result.txts)]
    return rows_from_boxes(items)


def _pdf_page_rows(page) -> str:
    """Text layer of a digital PDF, rebuilt as visual rows.

    Many lab PDFs store each table COLUMN as its own text run, so plain text
    extraction gives "Hemoglobin / 10.8 / g/dL / 13.0 - 17.0" on separate
    lines and the reference range gets lost. Using word positions keeps
    each table row together.
    """
    items = []
    for x0, y0, x1, y1, word, *_ in page.get_text("words"):
        items.append(([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], word))
    return rows_from_boxes(items)


def _ocr_pdf(doc) -> str:
    import numpy as np

    pages = []
    for page in list(doc)[:_MAX_OCR_PAGES]:
        pix = page.get_pixmap(dpi=_OCR_DPI)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        pages.append(_ocr_image(img[:, :, :3]))
    return "\n".join(pages)


def _ocr_image_bytes(data: bytes) -> str:
    import numpy as np
    import pymupdf

    pix = pymupdf.Pixmap(data)
    if pix.alpha or pix.n != 3:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        if pix.alpha:
            pix = pymupdf.Pixmap(pix, 0)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    return _ocr_image(img[:, :, :3])


def extract_text(data: bytes) -> tuple[str, str]:
    """Return (text, method). Never raises: unreadable input gives ("", method)."""
    if is_image(data):
        if not ocr_available():
            return "", METHOD_OCR_UNAVAILABLE
        try:
            return _ocr_image_bytes(data), METHOD_OCR
        except Exception:
            return "", METHOD_UNREADABLE
    try:
        doc = _open_pdf(data)
        text = "\n".join(_pdf_page_rows(page) for page in doc)
    except Exception:
        return "", METHOD_UNREADABLE
    if len(text.strip()) >= _MIN_TEXT_CHARS_PER_PAGE * max(1, len(doc)):
        return text, METHOD_TEXT
    # Little or no text layer -> it's a scan.
    if not ocr_available():
        return text, METHOD_OCR_UNAVAILABLE
    try:
        return _ocr_pdf(doc), METHOD_OCR
    except Exception:
        return text, METHOD_UNREADABLE


# --------------------------------------------------------------------------- #
# 2. Marker parsing
# --------------------------------------------------------------------------- #
_NUM = r"\d+(?:\.\d+)?"
# A standalone number: not glued to letters (so "A1c" or "B12" give nothing).
_STANDALONE_NUM = re.compile(r"(?<![A-Za-z0-9.])(" + _NUM + r")(?![A-Za-z0-9])")
_PARENS = re.compile(r"\([^)]*\)")
_RANGE_BETWEEN = re.compile(r"(" + _NUM + r")\s*(?:-|–|to)\s*(" + _NUM + r")")
_RANGE_BELOW = re.compile(r"(?:<|≤|<=|up\s*to|less\s+than)\s*=?\s*(" + _NUM + r")", re.I)
_RANGE_ABOVE = re.compile(r"(?:>|≥|>=|more\s+than|greater\s+than)\s*=?\s*(" + _NUM + r")", re.I)


def _alias_pattern(alias: str) -> re.Pattern:
    # whole-word match; inner spaces/hyphens/commas in the alias are flexible
    parts = [re.escape(p) for p in re.split(r"[\s,\-]+", alias) if p]
    return re.compile(r"(?<![a-z0-9])" + r"[\s,\-]*".join(parts) + r"(?![a-z0-9])", re.I)


_ALIAS_PATTERNS: dict[str, list[re.Pattern]] = {
    key: [_alias_pattern(a) for a in sorted(m.aliases, key=len, reverse=True)]
    for key, m in MARKERS.items()
}


def _parse_range(rest: str) -> tuple[float | None, float | None]:
    """Find a printed reference interval after the result value."""
    m = _RANGE_BETWEEN.search(rest)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        if lo <= hi:
            return lo, hi
    m = _RANGE_BELOW.search(rest)
    if m:
        return None, float(m.group(1))
    m = _RANGE_ABOVE.search(rest)
    if m:
        return float(m.group(1)), None
    return None, None


def _value_and_range(after_alias: str) -> tuple[float, str] | None:
    """First standalone number after the test name, plus the text after it.

    Parenthesised notes are dropped first so "Vitamin D (25-OH) 18" reads 18,
    and "Glycated Hemoglobin (HbA1c) 7.4" reads 7.4.
    """
    cleaned = _PARENS.sub(" ", after_alias)
    m = _STANDALONE_NUM.search(cleaned)
    if not m:
        return None
    # A number directly preceded by "<" / ">" is a range, not a result.
    before = cleaned[: m.start()].rstrip()
    if before.endswith(("<", ">", "=", "-")):
        return None
    return float(m.group(1)), cleaned[m.end():]


def _status(value: float, lo: float | None, hi: float | None) -> str:
    if lo is not None and value < lo:
        return "low"
    if hi is not None and value > hi:
        return "high"
    return "normal"


def _implication(marker: Marker, status: str) -> str:
    if status == "high":
        return marker.implication_high
    if status == "low":
        return marker.implication_low
    return "Within the typical range."


def build_finding(marker: Marker, value: float, lo: float | None, hi: float | None,
                  source: str) -> ParsedFinding:
    if lo is None and hi is None:  # nothing printed -> default range
        lo, hi, source = marker.low, marker.high, "default"
    status = _status(value, lo, hi)
    return ParsedFinding(
        marker_key=marker.key, label=marker.label, value=value, unit=marker.unit,
        status=status, nutrition_implication=_implication(marker, status),
        ref_low=lo, ref_high=hi, range_source=source,
    )


def parse_markers(text: str) -> list[ParsedFinding]:
    """Find recognised tests in report text, one finding per test.

    Works line by line (lab reports are tables). For each test, the longest
    matching name wins; lines naming a *different* test (see Marker.exclude)
    are skipped; if the value is not on the name's line (wrapped OCR), the next
    line is tried.
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    found: dict[str, ParsedFinding] = {}
    used_lines: set[int] = set()

    for key, marker in MARKERS.items():
        for idx, line in enumerate(lines):
            if idx in used_lines:
                continue
            low = line.lower()
            if any(ex in low for ex in marker.exclude):
                continue
            match = next((m for p in _ALIAS_PATTERNS[key] if (m := p.search(line))), None)
            if not match:
                continue
            got = _value_and_range(line[match.end():])
            if got is None and idx + 1 < len(lines):
                got = _value_and_range(lines[idx + 1])
            if got is None:
                continue
            value, rest = got
            lo, hi = _parse_range(rest)
            found[key] = build_finding(marker, value, lo, hi, "report")
            used_lines.add(idx)
            break
    # Keep the catalogue order so related tests sit together in the UI.
    return [found[k] for k in MARKERS if k in found]


# --------------------------------------------------------------------------- #
# 3. Values NUTRIVA does not analyse (shown so nothing is silently ignored)
# --------------------------------------------------------------------------- #
_UNITS = (
    "mg/dl", "g/dl", "u/ml", "ng/ml", "pg/ml", "µiu/ml", "uiu/ml", "miu/l", "miu/ml",
    "mmol/l", "µmol/l", "umol/l", "iu/l", "u/l", "fl", "pg", "%", "mm/hr",
    "cells/cumm", "/cumm", "lakhs/cumm", "million/cumm", "10^3/µl", "10^3/ul",
    "10^6/µl", "10^6/ul", "meq/l", "µg/dl", "ug/dl", "mcg/dl", "ratio",
)
_UNIT_RE = re.compile(
    r"(" + _NUM + r")\s*(" + "|".join(re.escape(u) for u in sorted(_UNITS, key=len, reverse=True)) + r")(?![a-z])",
    re.I,
)
_NOISE = re.compile(
    r"\b(age|date|tel|phone|page|lab no|fax|collected|reported|registered|"
    r"sample|barcode)\b|www|@", re.I,
)


def other_values(text: str, findings: list[ParsedFinding]) -> list[OtherValue]:
    """Lines that look like "Test name  value  unit  range" but aren't one of
    NUTRIVA's markers - listed under "Other values in your report"."""
    found_keys = {f.marker_key for f in findings}
    known_lines = set()
    for line in text.splitlines():
        low = line.lower()
        for key in found_keys:
            if any(ex in low for ex in MARKERS[key].exclude):
                continue
            if any(p.search(line) for p in _ALIAS_PATTERNS[key]):
                known_lines.add(line)
    out: list[OtherValue] = []
    seen: set[str] = set()
    for line in text.splitlines():
        if line in known_lines:
            continue
        low = line.lower()
        # Table rows are short; long lines are notes/prose ("excluded in 90% cases...").
        if _NOISE.search(low) or len(line.split()) > 10:
            continue
        m = _UNIT_RE.search(line)
        if not m:
            continue
        name = _PARENS.sub("", line[: m.start()]).strip(" :.-\t")
        name = re.sub(r"\s{2,}", " ", name)
        if not re.search(r"[A-Za-z]{3,}", name) or len(name) > 60:
            continue
        name = re.sub(r"\s*" + _NUM + r"\s*$", "", name).strip()
        reference = line[m.end():].strip()
        # After the unit a table row has a range or a flag, not a sentence.
        if reference and (len(reference.split()) > 5 or not re.search(r"\d|^[HL*]$", reference)):
            continue
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        out.append(OtherValue(name=name, value=m.group(1), unit=m.group(2), reference=reference[:40]))
        if len(out) >= 30:
            break
    return out


# --------------------------------------------------------------------------- #
# 4. Concerns + summary
# --------------------------------------------------------------------------- #
def detect_concerns(findings: list) -> list[ConcernHit]:
    """Group out-of-range findings into nutrition concerns (one per concern).

    Accepts ParsedFinding or ORM HealthFinding rows (both have marker_key,
    label, status).
    """
    hits: dict[str, ConcernHit] = {}
    for f in findings:
        marker = MARKERS.get(f.marker_key)
        if marker is None:
            continue
        key = marker.concern_high if f.status == "high" else (
            marker.concern_low if f.status == "low" else "")
        if key and key in CONCERNS:
            hits.setdefault(key, ConcernHit(key)).triggered_by.append(f.label)
    order = list(CONCERNS)
    return sorted(hits.values(), key=lambda h: order.index(h.key))


def rule_based_summary(findings: list[ParsedFinding], method: str = METHOD_TEXT) -> str:
    """Deterministic summary used when the AI layer is unavailable."""
    if not findings:
        if method == METHOD_OCR_UNAVAILABLE:
            return ("This looks like a scanned report, and the OCR reader isn't "
                    "installed on this server, so no values could be read.")
        return ("No recognised test values were found in this report. Check the "
                "'Other values' list below, or try a clearer copy of the report.")
    flagged = [f for f in findings if f.status != "normal"]
    if not flagged:
        return (f"Found {len(findings)} test value(s), all within the usual range. "
                "Nothing needs to change in your plan.")
    if len(flagged) <= 3:
        detail = "; ".join(f"{f.label} is {f.status} ({f.value:g} {f.unit})" for f in flagged)
    else:  # keep long reports readable - the table has every number
        detail = ", ".join(f.label for f in flagged)
    return (f"Found {len(findings)} test value(s); {len(flagged)} outside the usual "
            f"range: {detail}. Choose below which ones NUTRIVA should use in your meal plan.")
