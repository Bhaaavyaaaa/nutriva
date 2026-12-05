"""
Adaptive Recovery + Habit configuration (spec §15, §16).

All recovery behaviour is nutrient-specific and bounded here, so the "why" is
auditable and safe. The key safety rule: WATER is never banked - hydration
missed on one day is not added onto future days.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RecoveryRule:
    nutrient: str
    redistribute: bool          # can a deficit be carried forward at all?
    window_days: int            # over how many upcoming days
    allocation_factor: float    # fraction of the deficit that is recovered
    per_day_cap: float          # max added to any single day
    decay: float                # each day in the window gets a bit less
    note: str


RECOVERY_RULES: dict[str, RecoveryRule] = {
    # Protein CAN be sensibly caught up over a few days.
    "protein": RecoveryRule(
        nutrient="protein",
        redistribute=True,
        window_days=3,
        allocation_factor=0.75,   # recover 75% of the gap, not 100%
        per_day_cap=25.0,         # never add more than 25 g to a day
        decay=0.8,                # day 2 gets 80% of day 1, etc.
        note="Protein can be caught up gradually, so part of the gap moves to the next few days.",
    ),
    # Calories: conservative - only a small carry-forward on a shortfall.
    "calories": RecoveryRule(
        nutrient="calories",
        redistribute=True,
        window_days=2,
        allocation_factor=0.4,
        per_day_cap=250.0,
        decay=0.7,
        note="Calories are handled cautiously - only a small part of a shortfall carries forward.",
    ),
    # Water is NEVER banked. Redistribute=False -> no future allocation ever.
    "water": RecoveryRule(
        nutrient="water",
        redistribute=False,
        window_days=0,
        allocation_factor=0.0,
        per_day_cap=0.0,
        decay=1.0,
        note="Hydration is not banked - missed water is a same-day nudge, never added to future days.",
    ),
}

# A deficit must be at least this big (in a nutrient's unit) to bother recovering.
MIN_DEFICIT = {"protein": 10.0, "calories": 200.0, "water": 0.0}

# Habit engine: how many recent days to analyse, and the "recurring" threshold.
HABIT_LOOKBACK_DAYS = 5
HABIT_MISS_THRESHOLD = 0.6   # missed on >= 60% of tracked days -> a pattern
