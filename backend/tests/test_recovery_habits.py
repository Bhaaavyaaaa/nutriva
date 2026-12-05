"""
Recovery + habit engine tests.

Includes the two safety-critical checks:
  - protein deficit is redistributed with decay and a per-day cap
  - WATER is NEVER banked (redistribute=False -> empty allocation)
"""

from __future__ import annotations

import datetime as dt

from app.engines.habit_engine import DayTotals, detect_patterns
from app.engines.recovery_engine import plan_recovery

START = dt.date(2026, 9, 20)


# --- Recovery: protein ------------------------------------------------------ #
def test_protein_deficit_is_redistributed_over_window():
    plan = plan_recovery(nutrient="protein", deficit=30, start_date=START)
    assert plan.redistributed is True
    assert len(plan.allocations) == 3               # window_days = 3
    # recovers 75% of 30 = 22.5, spread with decay
    assert 20 <= plan.total_allocated <= 23
    amounts = list(plan.allocations.values())
    assert amounts[0] > amounts[1] > amounts[2]     # geometric decay
    assert all(a <= 25 for a in amounts)            # per-day cap


def test_small_protein_deficit_is_not_redistributed():
    plan = plan_recovery(nutrient="protein", deficit=5, start_date=START)
    assert plan.redistributed is False
    assert plan.allocations == {}


def test_protein_per_day_cap_is_enforced():
    # Huge deficit -> each day still capped at 25 g.
    plan = plan_recovery(nutrient="protein", deficit=500, start_date=START)
    assert all(a <= 25 for a in plan.allocations.values())


# --- Recovery: water safety (THE hydration guarantee) ----------------------- #
def test_water_is_never_banked():
    plan = plan_recovery(nutrient="water", deficit=2000, start_date=START)
    assert plan.redistributed is False
    assert plan.allocations == {}          # nothing carried to future days
    assert "not banked" in plan.note.lower()


# --- Recovery: calories are conservative ------------------------------------ #
def test_calories_recovery_is_small_and_capped():
    plan = plan_recovery(nutrient="calories", deficit=1000, start_date=START)
    assert plan.redistributed is True
    assert len(plan.allocations) == 2               # window_days = 2
    assert all(a <= 250 for a in plan.allocations.values())
    # only 40% recovered
    assert plan.total_allocated <= 400


# --- Habits ----------------------------------------------------------------- #
def _day(date, protein, water, meals):
    return DayTotals(
        date=date, protein=protein, protein_target=100,
        water_ml=water, water_target=3000, calories=1800,
        calories_target=2200, meals_logged=meals,
    )


def test_recurring_protein_gap_detected():
    days = [_day(f"2026-09-1{i}", protein=50, water=3000, meals=3) for i in range(5)]
    keys = {p.key for p in detect_patterns(days)}
    assert "protein_gap" in keys


def test_low_hydration_detected():
    days = [_day(f"2026-09-1{i}", protein=100, water=1200, meals=3) for i in range(5)]
    keys = {p.key for p in detect_patterns(days)}
    assert "low_hydration" in keys


def test_no_patterns_when_on_track():
    days = [_day(f"2026-09-1{i}", protein=100, water=3000, meals=3) for i in range(5)]
    assert detect_patterns(days) == []


def test_insufficient_data_yields_no_patterns():
    assert detect_patterns([_day("2026-09-10", 50, 1000, 1)]) == []
