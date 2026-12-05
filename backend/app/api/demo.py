"""
Demo data seeding (spec §35).

POST /demo/seed populates the current user with several days of realistic
tracking that deliberately creates a recurring protein gap and an active
recovery event, plus a sample medical report - so a reviewer sees a fully alive
system without entering a week of data by hand.

Idempotent-ish: it clears the user's existing logs/reports first, then reseeds.
"""

from __future__ import annotations

import datetime as dt
import random

from fastapi import APIRouter, Depends
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.engines.food_repository import load_foods
from app.models.medical import MedicalReport
from app.models.tracking import FoodLog, RecoveryEvent, WaterLog
from app.models.user import User
from app.services import medical_service, profile_service
from app.services import tracking_service as tk

router = APIRouter(prefix="/demo", tags=["demo"])

# A default profile applied if the user hasn't onboarded, so seeding always works.
_DEMO_PROFILE = {
    "age": 34, "sex": "male", "height_cm": 174, "weight_kg": 76,
    "goal": "consistency", "activity_level": "moderate",
    "dietary_preference": "non_vegetarian",
    # Gluten + peanut allergy — demonstrates the hard-filter (bread/chapati blocked).
    "conditions": ["anemia"], "allergies": ["peanuts", "wheat_gluten"],
    "meals_per_day": 4, "sleep_hours": 6.5, "water_baseline_ml": 2000,
    "work_pattern": "desk", "health_notes": "Demo user.",
    "cuisine": "indian_mixed", "concern": "protein_needs",
    "dislikes": [], "region": "India",
}

# Pantry seeded for the demo — includes gluten items to prove they never enter a plan.
_DEMO_PANTRY = [
    ("Whole wheat bread", 8, "slices"),
    ("Roti / chapati (whole wheat)", 6, "pieces"),
    ("Cooked white rice", 500, "g"),
    ("Cooked toor dal", 400, "g"),
    ("Soybean cooked", 250, "g"),
    ("Palak (spinach) cooked", 200, "g"),
    ("Curd (dahi)", 400, "g"),
    ("Boiled egg", 6, "pieces"),
]


@router.post("/seed")
def seed(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    # Ensure a profile exists.
    if profile_service.get_profile(db, current_user) is None:
        from app.schemas.profile import ProfileUpsert
        profile_service.upsert_profile(db, current_user, ProfileUpsert(**_DEMO_PROFILE))
    profile = profile_service.get_engine_profile(db, current_user)

    # Clear prior demo data for a clean slate.
    from app.models.mealplan import MealPlan, PantryItem
    for model in (FoodLog, WaterLog, RecoveryEvent, PantryItem):
        db.execute(delete(model).where(model.user_id == current_user.id))
    # Parents with children are deleted through the ORM so the cascade runs
    # on any database (findings with reports, meals/items with plans).
    for model in (MedicalReport, MealPlan):
        for row in db.scalars(select(model).where(model.user_id == current_user.id)):
            db.delete(row)
    db.commit()

    targets = tk.targets_for(db, current_user)
    today = dt.date.today()
    rng = random.Random(current_user.id)  # stable per user

    from app.engines.meal_generator import is_indulgent

    safe = [
        f for f in load_foods()
        if not (set(f.allergens) & set(profile.allergies)) and not is_indulgent(f)
        and f.calories >= 60
    ]
    # Carb-heavy, protein-light foods: a realistic diet that hits calories
    # but keeps missing protein (the pattern NUTRIVA should catch).
    low_protein = [
        f for f in safe
        if f.protein * 4 / f.calories < 0.12 and not set(f.tags) & {"fat", "beverage"}
    ]
    protein_rich = sorted(safe, key=lambda f: f.protein, reverse=True)[:8]

    def seed_day(day: dt.date, *, cal_share: float, protein_ok: bool) -> None:
        meals = ["breakfast", "lunch", "snack", "dinner"]
        cal_goal = targets.calories * cal_share
        eaten = 0.0
        i = 0
        if protein_ok:  # a good day: protein foods first
            for f in rng.sample(protein_rich, k=3):
                tk.log_food(db, current_user, food_id=f.id, servings=1.5,
                            meal=meals[i % 4], log_date=day)
                eaten += f.calories * 1.5
                i += 1
        while eaten < cal_goal and i < 12:
            f = rng.choice(low_protein)
            servings = 1.5 if f.calories < 150 else 1.0
            tk.log_food(db, current_user, food_id=f.id, servings=servings,
                        meal=meals[i % 4], log_date=day)
            eaten += f.calories * servings
            i += 1

    # Last 5 days (not today): calories ~85-95% of target, protein short on
    # 4 of 5 days (day 3 is a good day), water below target most days.
    for i in range(5, 0, -1):
        day = today - dt.timedelta(days=i)
        seed_day(day, cal_share=rng.uniform(0.85, 0.95), protein_ok=(i == 3))
        tk.log_water(db, current_user, amount_ml=rng.choice([1200, 1400, 1600]), log_date=day)

    # Today: a light breakfast so the dashboard shows work remaining.
    f = rng.choice(low_protein)
    tk.log_food(db, current_user, food_id=f.id, servings=1.0, meal="breakfast", log_date=today)
    tk.log_water(db, current_user, amount_ml=500, log_date=today)

    # Build recovery from yesterday's shortfall.
    tk.run_recovery(db, current_user, today=today)

    # Attach a sample medical report matching the demo condition (anemia).
    from pathlib import Path
    sample = Path(__file__).resolve().parent.parent.parent / "sample_data" / "sample_report_anemia.pdf"
    if sample.exists():
        medical_service.process_upload(
            db, current_user, "sample_report_anemia.pdf", sample.read_bytes()
        )

    # Seed the pantry (with gluten items that the plan must exclude).
    from app.services import mealplan_service, pantry_service
    for name, qty, unit in _DEMO_PANTRY:
        pantry_service.add_item(db, current_user, name=name, quantity=qty, unit=unit)

    # Generate a pantry-first meal plan for today.
    plan = mealplan_service.generate_and_save(
        db, current_user, meal_count=4, days=1, pantry_first=True, seed=current_user.id
    )

    return {
        "detail": "Demo data loaded.",
        "days_seeded": 5,
        "protein_target": targets.protein_g,
        "pantry_items": len(_DEMO_PANTRY),
        "meals_generated": len(plan.meals),
    }
