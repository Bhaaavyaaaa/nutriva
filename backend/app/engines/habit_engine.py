"""
Habit Learning Engine (spec §15, §46) - transparent rules + statistics.

NOT a trained ML model (and it never claims to be). It reads a few days of
tracked totals vs targets and surfaces recurring patterns with a plain reason.
Every pattern degrades gracefully with little data.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.rules.recovery_config import HABIT_LOOKBACK_DAYS, HABIT_MISS_THRESHOLD


@dataclass(frozen=True)
class DayTotals:
    """One tracked day: what was consumed vs the day's targets."""

    date: str
    protein: float
    protein_target: float
    water_ml: float
    water_target: float
    calories: float
    calories_target: float
    meals_logged: int


@dataclass(frozen=True)
class Pattern:
    key: str
    title: str
    detail: str
    accent: str  # semantic colour for the UI: attention | health | brand


def _ratio_missed(days: list[DayTotals], got, target) -> float:
    if not days:
        return 0.0
    missed = sum(1 for d in days if target(d) > 0 and got(d) < 0.85 * target(d))
    return missed / len(days)


def detect_patterns(days: list[DayTotals]) -> list[Pattern]:
    """Return recurring patterns from the most recent tracked days."""
    days = sorted(days, key=lambda d: d.date)[-HABIT_LOOKBACK_DAYS:]
    if len(days) < 2:
        return []  # not enough data yet - handled as an empty state in the UI

    patterns: list[Pattern] = []
    n = len(days)

    # Recurring protein gap
    protein_miss = _ratio_missed(days, lambda d: d.protein, lambda d: d.protein_target)
    if protein_miss >= HABIT_MISS_THRESHOLD:
        missed_days = sum(
            1 for d in days if d.protein < 0.85 * d.protein_target and d.protein_target
        )
        patterns.append(
            Pattern(
                key="protein_gap",
                title="Recurring protein gap",
                detail=(
                    f"Protein came up short on {missed_days} of the last {n} tracked days. "
                    "NUTRIVA is prioritising high-protein options."
                ),
                accent="attention",
            )
        )

    # Low hydration consistency
    water_miss = _ratio_missed(days, lambda d: d.water_ml, lambda d: d.water_target)
    if water_miss >= HABIT_MISS_THRESHOLD:
        patterns.append(
            Pattern(
                key="low_hydration",
                title="Hydration has been low",
                detail=(
                    f"Water was below target on most of the last {n} days. "
                    "Try a glass with each meal - hydration isn't carried forward."
                ),
                accent="health",
            )
        )

    # Skipped meals
    avg_meals = sum(d.meals_logged for d in days) / n
    if avg_meals and avg_meals < 2.5:
        patterns.append(
            Pattern(
                key="skipped_meals",
                title="Meals often skipped",
                detail=(
                    f"You averaged {avg_meals:.1f} meals/day recently. "
                    "Regular meals make targets easier to hit."
                ),
                accent="brand",
            )
        )

    return patterns
