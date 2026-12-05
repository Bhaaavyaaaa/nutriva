"""Pydantic schemas for the health profile, plus the catalog response."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.rules.catalog import (
    ACTIVITY_LEVELS,
    ALLERGENS,
    CONDITIONS,
    DIETARY_PREFERENCES,
    GOALS,
    SEXES,
    WORK_PATTERNS,
)


def _in(mapping: dict[str, str], field_name: str):
    """Build a reusable validator that a value is a known catalog key."""

    def _check(value: str) -> str:
        if value not in mapping:
            allowed = ", ".join(mapping)
            raise ValueError(f"Invalid {field_name} '{value}'. Allowed: {allowed}")
        return value

    return _check


class ProfileUpsert(BaseModel):
    """Payload for creating or updating the profile (onboarding submits this)."""

    # Basics
    age: int = Field(ge=1, le=120)
    sex: str
    height_cm: float = Field(ge=50, le=250)
    weight_kg: float = Field(ge=10, le=400)

    # Goal & activity
    goal: str
    activity_level: str
    dietary_preference: str

    # Lifestyle
    meals_per_day: int = Field(default=3, ge=1, le=8)
    sleep_hours: float = Field(default=7.0, ge=0, le=24)
    water_baseline_ml: int = Field(default=2000, ge=0, le=8000)
    work_pattern: str = "desk"

    # Health
    conditions: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    health_notes: str | None = Field(default=None, max_length=2000)

    # --- V2 optional fields ---
    region: str | None = Field(default=None, max_length=80)
    cuisine: str = "no_preference"
    goal_secondary: str | None = None
    concern: str | None = None
    concern_note: str | None = Field(default=None, max_length=300)
    dislikes: list[str] = Field(default_factory=list)

    # --- validators (closed vocab; keeps engine inputs trustworthy) ---
    _v_sex = field_validator("sex")(_in(SEXES, "sex"))
    _v_goal = field_validator("goal")(_in(GOALS, "goal"))
    _v_activity = field_validator("activity_level")(_in(ACTIVITY_LEVELS, "activity level"))
    _v_diet = field_validator("dietary_preference")(_in(DIETARY_PREFERENCES, "dietary preference"))
    _v_work = field_validator("work_pattern")(_in(WORK_PATTERNS, "work pattern"))

    @field_validator("goal_secondary")
    @classmethod
    def _v_goal2(cls, v: str | None) -> str | None:
        if v and v not in GOALS:
            raise ValueError(f"Invalid secondary goal '{v}'.")
        return v

    @field_validator("conditions")
    @classmethod
    def _v_conditions(cls, v: list[str]) -> list[str]:
        bad = [c for c in v if c not in CONDITIONS]
        if bad:
            raise ValueError(f"Unsupported condition(s): {', '.join(bad)}")
        return sorted(set(v))

    @field_validator("allergies")
    @classmethod
    def _v_allergies(cls, v: list[str]) -> list[str]:
        bad = [a for a in v if a not in ALLERGENS]
        if bad:
            raise ValueError(f"Unknown allergen(s): {', '.join(bad)}")
        return sorted(set(v))


class ProfileRead(BaseModel):
    """Full profile returned to the client."""

    model_config = ConfigDict(from_attributes=True)

    age: int
    sex: str
    height_cm: float
    weight_kg: float
    goal: str
    activity_level: str
    dietary_preference: str
    meals_per_day: int
    sleep_hours: float
    water_baseline_ml: int
    work_pattern: str
    conditions: list[str]
    allergies: list[str]
    health_notes: str | None
    region: str | None = None
    cuisine: str = "no_preference"
    goal_secondary: str | None = None
    concern: str | None = None
    concern_note: str | None = None
    dislikes: list[str] = []
    onboarding_complete: bool


class Option(BaseModel):
    key: str
    label: str


class CatalogResponse(BaseModel):
    """Option sets the onboarding UI renders - keeps frontend in sync with keys."""

    sexes: list[Option]
    goals: list[Option]
    activity_levels: list[Option]
    dietary_preferences: list[Option]
    work_patterns: list[Option]
    conditions: list[Option]
    allergens: list[Option]
    cuisines: list[Option] = []
    concerns: list[Option] = []
