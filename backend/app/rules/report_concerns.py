"""
Report concerns: what an out-of-range lab value can mean for FOOD, and what
NUTRIVA changes in the plan if the user chooses to include it.

The user stays in control: concerns are only SUGGESTED from a report. Nothing
changes in the plan until the user ticks "Include in my meal plan". That is a
deliberate safety design - the app never diagnoses, it shows what it found and
the user (ideally with their doctor) decides.

Each concern applies through the existing engines, never around them:
  - `condition`: adds a condition rule (favour/caution tags, target nudges)
  - `allergen`:  adds a HARD filter, exactly like a declared allergy
Concerns with neither are shown for information only ("for your doctor").
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Concern:
    key: str
    title: str
    info: str             # what the value may mean, in plain language
    diet_change: str      # what NUTRIVA changes if included ("" = nothing)
    condition: str = ""   # condition rule key applied when included
    allergen: str = ""    # allergen hard-filter applied when included
    warning: str = ""     # safety note shown next to the checkbox

    @property
    def adjustable(self) -> bool:
        return bool(self.condition or self.allergen)


CONCERNS: dict[str, Concern] = {
    "blood_sugar": Concern(
        "blood_sugar", "High blood sugar",
        "Your sugar values are above the usual range, which is linked to diabetes "
        "or pre-diabetes.",
        "Favours low-GI, high-fibre foods and eases back on sugar and refined carbs.",
        condition="diabetes",
    ),
    "low_iron": Concern(
        "low_iron", "Low hemoglobin / iron",
        "Low values can mean iron-deficiency anaemia, which causes tiredness.",
        "Favours iron-rich foods (dals, leafy greens) with vitamin C to absorb them.",
        condition="anemia",
    ),
    "high_lipids": Concern(
        "high_lipids", "High cholesterol / blood fats",
        "Raised LDL, triglycerides or total cholesterol (or low HDL) affect heart health.",
        "Favours fibre, omega-3 and lean foods; flags fried and high saturated-fat foods.",
        condition="high_cholesterol",
    ),
    "gluten_reaction": Concern(
        "gluten_reaction", "Possible gluten reaction (celiac screening)",
        "A raised tTG-IgA antibody is a screening sign that the body may react to "
        "gluten (wheat, barley, rye). Only a doctor can confirm celiac disease.",
        "Removes ALL gluten foods (roti, bread, upma, pasta, oats) as a hard safety filter.",
        allergen="wheat_gluten",
        warning="Talk to your doctor before cutting out gluten. Confirmation tests "
                "need gluten in your diet, so stopping early can hide the result. "
                "Tick this if your doctor has advised a gluten-free diet.",
    ),
    "low_vitamin_d": Concern(
        "low_vitamin_d", "Low vitamin D",
        "Low vitamin D is very common in India and affects bones and energy.",
        "Favours vitamin-D foods such as eggs and fish. Sunlight matters most.",
        condition="low_vitamin_d",
    ),
    "low_b12": Concern(
        "low_b12", "Low vitamin B12",
        "Low B12 is common on vegetarian diets and can cause tiredness and tingling.",
        "Favours B12 sources: milk, curd, paneer, eggs, fish.",
        condition="low_b12",
    ),
    "high_uric_acid": Concern(
        "high_uric_acid", "High uric acid",
        "High uric acid can lead to gout (painful joints).",
        "Flags high-purine foods (red meat, prawns) and keeps you well hydrated.",
        condition="high_uric_acid",
    ),
    "thyroid": Concern(
        "thyroid", "Thyroid value outside range",
        "TSH outside the range can mean an under- or over-active thyroid.",
        "",
        warning="Thyroid is treated by your doctor. NUTRIVA does not change your "
                "plan for this.",
    ),
    "kidney": Concern(
        "kidney", "Creatinine above range",
        "High creatinine can be a sign the kidneys need checking.",
        "",
        warning="Protein needs with kidney concerns must be set by a doctor. "
                "NUTRIVA does not change your plan for this.",
    ),
}
