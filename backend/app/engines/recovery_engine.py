"""
Adaptive Recovery Engine (spec §16, §46) - pure, deterministic, testable.

Given a nutrient deficit, produce a per-day allocation over the recovery window:

    next_target[day] = base_target + min(allocation[day], per_day_cap)

with an allocation_factor (recover only part of the gap), geometric decay across
the window, and a per-day cap. Water always returns an empty allocation - it is
NEVER banked (the core safety guarantee).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from app.rules.recovery_config import MIN_DEFICIT, RECOVERY_RULES


@dataclass
class RecoveryPlan:
    nutrient: str
    deficit: float
    redistributed: bool
    allocations: dict[str, float] = field(default_factory=dict)  # ISO date -> amount
    note: str = ""

    @property
    def total_allocated(self) -> float:
        return round(sum(self.allocations.values()), 1)


def plan_recovery(
    *, nutrient: str, deficit: float, start_date: dt.date
) -> RecoveryPlan:
    """Build a recovery allocation for a deficit starting the day after `start_date`."""
    rule = RECOVERY_RULES.get(nutrient)
    if rule is None:
        return RecoveryPlan(nutrient=nutrient, deficit=deficit, redistributed=False)

    # Guardrails: too-small deficits and non-redistributable nutrients (water).
    if deficit < MIN_DEFICIT.get(nutrient, 0) or not rule.redistribute:
        return RecoveryPlan(
            nutrient=nutrient,
            deficit=round(deficit, 1),
            redistributed=False,
            note=rule.note if not rule.redistribute else "Deficit too small to redistribute.",
        )

    recoverable = deficit * rule.allocation_factor

    # Geometric weights across the window (day 1 highest), then normalise.
    weights = [rule.decay**i for i in range(rule.window_days)]
    weight_sum = sum(weights) or 1.0

    allocations: dict[str, float] = {}
    for i, w in enumerate(weights, start=1):
        share = recoverable * (w / weight_sum)
        share = min(share, rule.per_day_cap)  # hard per-day ceiling
        day = start_date + dt.timedelta(days=i)
        allocations[day.isoformat()] = round(share, 1)

    return RecoveryPlan(
        nutrient=nutrient,
        deficit=round(deficit, 1),
        redistributed=True,
        allocations=allocations,
        note=rule.note,
    )


def active_allocation_for(
    allocations: dict[str, float], on_date: dt.date
) -> float:
    """How much recovery this event adds to `on_date` (0 if none)."""
    return allocations.get(on_date.isoformat(), 0.0)
