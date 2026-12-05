"""
Condition-aware rules (spec §13).

Each supported condition maps to:
  - favor_tags:  food tags that make a food MORE suitable (score bonus)
  - caution_tags: tags that make a food LESS suitable (score penalty)
  - target_adjust: small, documented tweaks to nutrition targets
  - note: plain-language reason shown in the UI

These are explicit, configurable heuristics for a decision-support prototype.
They influence recommendations and gentle target nudges - they do NOT diagnose
or treat, and they never override the allergy hard-filter.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ConditionRule:
    key: str
    favor_tags: set[str]
    caution_tags: set[str]
    note: str
    # Multiplicative nudges on targets (1.0 = no change). Kept mild.
    protein_factor: float = 1.0
    fiber_factor: float = 1.0
    extra_notes: list[str] = field(default_factory=list)


CONDITION_RULES: dict[str, ConditionRule] = {
    "diabetes": ConditionRule(
        key="diabetes",
        favor_tags={"low_gi", "high_fiber", "whole_grain", "legume"},
        caution_tags={"high_sugar", "high_gi", "refined_carb"},
        note="Favours low-GI, high-fibre foods; eases back on added sugar and refined carbs.",
        fiber_factor=1.15,
    ),
    "hypertension": ConditionRule(
        key="hypertension",
        favor_tags={"low_sodium", "vegetable", "fruit", "high_potassium"},
        caution_tags={"high_sodium", "fried"},
        note="Favours low-sodium, potassium-rich foods; flags high-sodium items.",
    ),
    "high_cholesterol": ConditionRule(
        key="high_cholesterol",
        favor_tags={"high_fiber", "omega3", "healthy_fat", "lean", "legume"},
        caution_tags={"high_sat_fat", "fried"},
        note="Favours fibre, omega-3 and lean choices; flags saturated fat and fried foods.",
        fiber_factor=1.15,
    ),
    "anemia": ConditionRule(
        key="anemia",
        favor_tags={"high_iron", "vitamin_c", "legume", "leafy_green"},
        caution_tags=set(),
        note="Emphasises iron-rich foods (and vitamin C, which aids iron absorption).",
        protein_factor=1.05,
    ),
    # --- Rules reachable only from a confirmed report concern ---------------
    "low_vitamin_d": ConditionRule(
        key="low_vitamin_d",
        favor_tags={"vitamin_d"},
        caution_tags=set(),
        note="Favours vitamin-D foods (eggs, fish).",
    ),
    "low_b12": ConditionRule(
        key="low_b12",
        favor_tags={"vitamin_b12"},
        caution_tags=set(),
        note="Favours vitamin-B12 sources (dairy, eggs, fish).",
    ),
    "high_uric_acid": ConditionRule(
        key="high_uric_acid",
        favor_tags={"hydrating", "low_fat"},
        caution_tags={"high_purine"},
        note="Flags high-purine foods (red meat, prawns) and favours hydration.",
    ),
}


def combined_favor_caution(conditions: list[str]) -> tuple[set[str], set[str]]:
    """Union of favour/caution tags across a user's conditions."""
    favor: set[str] = set()
    caution: set[str] = set()
    for c in conditions:
        rule = CONDITION_RULES.get(c)
        if rule:
            favor |= rule.favor_tags
            caution |= rule.caution_tags
    return favor, caution


def target_factors(conditions: list[str]) -> tuple[float, float]:
    """Combined protein and fibre factors (multiplied across conditions)."""
    protein_f = 1.0
    fiber_f = 1.0
    for c in conditions:
        rule = CONDITION_RULES.get(c)
        if rule:
            protein_f *= rule.protein_factor
            fiber_f *= rule.fiber_factor
    return protein_f, fiber_f
