"""
Dashboard + insights composition (Phase 5-8).

Builds the "Today's Health State" payload: it runs the adaptive step, computes
each nutrient's effective target (base + recovery), picks the priority nutrient,
asks the recommendation engine for the best next food, and assembles the "why".
"""

from __future__ import annotations

import datetime as dt
import json

from sqlalchemy.orm import Session

from app.engines.recommendation_engine import RemainingNeeds, recommend
from app.models.user import User
from app.services import ai_service, profile_service, tracking_service as tk


def _pct(consumed: float, target: float) -> int:
    if target <= 0:
        return 100
    return max(0, min(100, round(consumed / target * 100)))


def build_dashboard(db: Session, user: User, *, today: dt.date) -> dict:
    # 1) Adaptive step first: a past shortfall may reshape today's targets.
    tk.run_recovery(db, user, today=today)

    profile = profile_service.get_engine_profile(db, user)
    targets = tk.targets_for(db, user)

    food = tk._sum_food(db, user, today)
    water_ml = tk._sum_water(db, user, today)

    # Per-nutrient state with recovery boosts (protein + calories only).
    def nutrient(key, label, consumed, base, unit):
        boost = tk.recovery_boost(db, user, key, today) if key in ("protein", "calories") else 0.0
        eff = base + boost
        return {
            "key": key, "label": label, "consumed": round(consumed, 1),
            "base_target": round(base, 1), "recovery_boost": round(boost, 1),
            "effective_target": round(eff, 1),
            "remaining": round(max(0.0, eff - consumed), 1),
            "percent": _pct(consumed, eff), "unit": unit,
        }

    protein = nutrient("protein", "Protein", food["protein"], targets.protein_g, "g")
    calories = nutrient("calories", "Calories", food["calories"], targets.calories, "kcal")
    fiber = nutrient("fiber", "Fibre", food["fiber"], targets.fiber_g, "g")
    # Water: NEVER gets a recovery boost (safety guarantee).
    water = nutrient("water", "Water", water_ml, targets.water_ml, "ml")

    nutrients = [protein, calories, fiber]
    overall = round(sum(n["percent"] for n in nutrients + [water]) / 4)

    # Priority = the most behind of protein/fibre/water (things we can act on).
    candidates = [protein, fiber, water]
    priority = min(candidates, key=lambda n: n["percent"])
    if priority["percent"] >= 100:
        priority_key = None
        priority_msg = "You're on track across the board today. Nice work."
    else:
        priority_key = priority["key"]
        priority_msg = f"{priority['label']} is your current priority."

    # Adaptive recommendation: best safe food to close the biggest remaining gap.
    needs = RemainingNeeds(
        protein_g=protein["remaining"], calories=calories["remaining"],
        fiber_g=fiber["remaining"],
    )
    recs = recommend(
        allergies=profile.allergies, dietary_preference=profile.dietary_preference,
        conditions=profile.conditions, needs=needs, limit=1,
    )
    if priority_key == "water" and water["remaining"] > 0:
        adaptive = f"Have about {int(water['remaining'])} ml more water through the day."
    elif recs:
        top = recs[0].food
        adaptive = f"Add {top.name} ({top.serving_size}) to help close today's gap."
    else:
        adaptive = "Keep going - log your next meal to see a tailored suggestion."

    # Why (rule-based, optionally improved by AI).
    boosted = [n for n in (protein, calories) if n["recovery_boost"] > 0]
    why_parts = []
    if priority_key:
        why_parts.append(
            f"{priority['label'].lower()} is {priority['percent']}% of today's target"
        )
    if boosted:
        b = boosted[0]
        why_parts.append(
            f"an earlier {b['label'].lower()} shortfall added "
            f"+{b['recovery_boost']:g}{b['unit']} to today"
        )
    if profile.conditions:
        why_parts.append("your health profile shapes which foods are prioritised")
    base_why = "Based on " + ", and ".join(why_parts) + "." if why_parts else (
        "Based on your profile and today's intake so far."
    )
    ai_ctx = (
        f"Priority: {priority_msg} Recommendation: {adaptive} "
        f"Conditions: {', '.join(profile.conditions) or 'none'}."
    )
    why, ai_used = ai_service.explain_recommendations(ai_ctx, base_why)

    return {
        "date": today.isoformat(),
        "overall_percent": overall,
        "nutrients": nutrients,
        "water": water,
        "priority_nutrient": priority_key,
        "priority_message": priority_msg,
        "adaptive_recommendation": adaptive,
        "why": why,
        "ai_generated_why": ai_used,
        "active_recovery": _active_recovery_payload(db, user),
        "meals_logged": food["meals"],
    }


def _active_recovery_payload(db: Session, user: User) -> list[dict]:
    from app.rules.recovery_config import RECOVERY_RULES

    out = []
    for ev in tk.active_recovery(db, user):
        allocs = json.loads(ev.allocations_json)
        out.append({
            "nutrient": ev.nutrient,
            "deficit": ev.deficit,
            "total_allocated": round(sum(allocs.values()), 1),
            "allocations": [{"date": d, "amount": a} for d, a in sorted(allocs.items())],
            "note": RECOVERY_RULES[ev.nutrient].note if ev.nutrient in RECOVERY_RULES else "",
            "origin_date": ev.origin_date.isoformat(),
        })
    return out


def build_insights(db: Session, user: User, *, today: dt.date) -> dict:
    from app.rules.recovery_config import HABIT_LOOKBACK_DAYS

    tk.run_recovery(db, user, today=today)
    patterns = tk.detect_habits(db, user, today=today)
    history = tk.day_history(db, user, today=today, lookback=HABIT_LOOKBACK_DAYS)
    return {
        "patterns": [p.__dict__ for p in patterns],
        "active_recovery": _active_recovery_payload(db, user),
        "tracked_days": len(history),
    }
