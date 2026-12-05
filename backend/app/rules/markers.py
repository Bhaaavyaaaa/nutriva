"""
Health markers (spec §8): the closed set of lab tests NUTRIVA recognises,
their default reference ranges, and which nutrition CONCERN an out-of-range
value points to.

Deterministic and configurable - add a marker by adding one entry. Default
ranges are common adult ranges for a prototype; when a report prints its own
reference interval, the parser uses the LAB'S range instead (labs differ).
Nothing here diagnoses anything.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Marker:
    key: str
    label: str
    unit: str
    # inclusive normal band used when the report prints no range
    low: float
    high: float
    # names this test goes by on Indian lab reports (matched as whole words)
    aliases: tuple[str, ...]
    implication_high: str
    implication_low: str
    # concern key (see app.rules.report_concerns) raised when high / low
    concern_high: str = ""
    concern_low: str = ""
    # if a line contains any of these, it is a DIFFERENT test - skip it
    # (e.g. "Glycated Hemoglobin" must not be read as Hemoglobin)
    exclude: tuple[str, ...] = ()


MARKERS: dict[str, Marker] = {
    # --- Blood sugar ---------------------------------------------------------
    "hba1c": Marker(
        "hba1c", "HbA1c", "%", 4.0, 5.7,
        ("hba1c", "hb a1c", "glycated hemoglobin", "glycated haemoglobin",
         "glycosylated hemoglobin", "glycosylated haemoglobin", "a1c"),
        "Elevated - favour low-GI, high-fibre foods and limit added sugar.",
        "Low - usually not a nutrition concern on its own.",
        concern_high="blood_sugar",
        exclude=("estimated average", "eag"),
    ),
    "fasting_glucose": Marker(
        "fasting_glucose", "Fasting glucose", "mg/dL", 70, 99,
        ("fasting glucose", "fasting blood glucose", "fasting blood sugar",
         "fasting plasma glucose", "glucose fasting", "glucose, fasting",
         "blood sugar fasting", "fbs"),
        "Elevated - moderate refined carbs; prefer low-GI, high-fibre meals.",
        "Low - ensure regular, balanced meals.",
        concern_high="blood_sugar",
    ),
    "pp_glucose": Marker(
        "pp_glucose", "Post-meal glucose (PP)", "mg/dL", 70, 140,
        ("post prandial", "postprandial", "glucose pp", "glucose, pp",
         "blood sugar pp", "pp glucose", "ppbs", "plasma glucose pp"),
        "Elevated after meals - smaller carb portions and more fibre help.",
        "Low - ensure regular, balanced meals.",
        concern_high="blood_sugar",
    ),
    "random_glucose": Marker(
        "random_glucose", "Random glucose", "mg/dL", 70, 140,
        ("random blood sugar", "random glucose", "glucose random",
         "glucose, random", "rbs"),
        "Elevated - favour low-GI, high-fibre foods.",
        "Low - ensure regular, balanced meals.",
        concern_high="blood_sugar",
    ),
    # --- Iron / blood --------------------------------------------------------
    "hemoglobin": Marker(
        "hemoglobin", "Hemoglobin", "g/dL", 12.0, 17.0,
        ("hemoglobin", "haemoglobin", "hgb", "hb"),
        "High - not typically a nutrition target.",
        "Low - emphasise iron-rich foods and vitamin C for absorption.",
        concern_low="low_iron",
        exclude=("a1c", "glycated", "glycosylated", "corpuscular", "mch"),
    ),
    "ferritin": Marker(
        "ferritin", "Ferritin", "ng/mL", 20, 250,
        ("ferritin", "serum ferritin"),
        "High - not a diet target; your doctor may look into it.",
        "Low iron stores - emphasise iron-rich foods with vitamin C.",
        concern_low="low_iron",
    ),
    "serum_iron": Marker(
        "serum_iron", "Serum iron", "µg/dL", 60, 170,
        ("serum iron", "iron, serum", "iron serum", "iron"),
        "High - not a diet target.",
        "Low - emphasise iron-rich foods with vitamin C.",
        concern_low="low_iron",
        exclude=("binding", "tibc", "saturation", "uibc"),
    ),
    # --- Lipids --------------------------------------------------------------
    "total_cholesterol": Marker(
        "total_cholesterol", "Total cholesterol", "mg/dL", 125, 200,
        ("total cholesterol", "cholesterol total", "cholesterol, total",
         "serum cholesterol", "cholesterol"),
        "Elevated - favour fibre and unsaturated fats; limit saturated fat.",
        "Low - usually not a nutrition concern.",
        concern_high="high_lipids",
        exclude=("hdl", "ldl", "vldl", "ratio", "non"),
    ),
    "ldl": Marker(
        "ldl", "LDL cholesterol", "mg/dL", 0, 100,
        ("ldl cholesterol", "ldl-c", "ldl", "low density lipoprotein"),
        "Elevated - reduce saturated/fried foods; increase soluble fibre.",
        "Low - generally favourable.",
        concern_high="high_lipids",
        exclude=("vldl", "ratio", "very low"),
    ),
    "hdl": Marker(
        "hdl", "HDL cholesterol", "mg/dL", 40, 100,
        ("hdl cholesterol", "hdl-c", "hdl", "high density lipoprotein"),
        "High - generally protective.",
        "Low - include healthy fats (nuts, seeds, omega-3) and activity.",
        concern_low="high_lipids",
        exclude=("non-hdl", "non hdl", "ratio"),
    ),
    "triglycerides": Marker(
        "triglycerides", "Triglycerides", "mg/dL", 0, 150,
        ("triglycerides", "triglyceride", "tg"),
        "Elevated - cut back on sugar, refined carbs and fried food.",
        "Low - usually not a nutrition concern.",
        concern_high="high_lipids",
        exclude=("ttg", "transglutaminase", "ratio"),
    ),
    # --- Kidney / uric acid --------------------------------------------------
    "creatinine": Marker(
        "creatinine", "Creatinine", "mg/dL", 0.6, 1.3,
        ("serum creatinine", "creatinine"),
        "Elevated - protein intake should be set with your doctor.",
        "Low - usually not a nutrition concern.",
        concern_high="kidney",
        exclude=("urine", "ratio", "clearance", "egfr"),
    ),
    "uric_acid": Marker(
        "uric_acid", "Uric acid", "mg/dL", 3.5, 7.2,
        ("uric acid", "serum uric acid"),
        "Elevated - limit red meat and seafood; drink more water.",
        "Low - usually not a nutrition concern.",
        concern_high="high_uric_acid",
    ),
    # --- Vitamins ------------------------------------------------------------
    "vitamin_d": Marker(
        "vitamin_d", "Vitamin D", "ng/mL", 30, 100,
        ("25-oh vitamin d", "25 hydroxy vitamin d", "25-hydroxy vitamin d",
         "vitamin d total", "vitamin d3", "vitamin d", "vit d"),
        "High - within upper range.",
        "Low - include vitamin-D foods (eggs, fish) and safe sun exposure.",
        concern_low="low_vitamin_d",
    ),
    "vitamin_b12": Marker(
        "vitamin_b12", "Vitamin B12", "pg/mL", 200, 900,
        ("vitamin b12", "vitamin b 12", "vit b12", "cyanocobalamin", "b12"),
        "High - usually not a nutrition concern.",
        "Low - include dairy, eggs or fish (B12 is scarce in plant foods).",
        concern_low="low_b12",
    ),
    # --- Thyroid -------------------------------------------------------------
    "tsh": Marker(
        "tsh", "TSH (thyroid)", "µIU/mL", 0.4, 4.5,
        ("thyroid stimulating hormone", "tsh"),
        "Outside range - thyroid is managed by your doctor.",
        "Outside range - thyroid is managed by your doctor.",
        concern_high="thyroid", concern_low="thyroid",
    ),
    # --- Gluten (celiac screening) -------------------------------------------
    "ttg_iga": Marker(
        "ttg_iga", "tTG-IgA antibody (gluten)", "U/mL", 0, 4.0,
        ("tissue transglutaminase", "anti-ttg", "anti ttg", "ttg iga", "ttg-iga", "ttg"),
        "Raised - a screening sign of a reaction to gluten (wheat, barley, rye).",
        "Normal.",
        concern_high="gluten_reaction",
    ),
}
