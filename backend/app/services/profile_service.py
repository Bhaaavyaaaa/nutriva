"""
Profile service: upsert and read the user's profile + conditions + allergies.

Kept out of the route so the write is one transaction and the assembly of the
read model lives in one place. Conditions/allergies are replaced wholesale on
each upsert (simplest correct behaviour for an onboarding/edit form).
"""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.profile import Allergy, HealthCondition, Profile
from app.models.user import User
from app.schemas.profile import ProfileRead, ProfileUpsert


def get_profile(db: Session, user: User) -> ProfileRead | None:
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if profile is None:
        return None
    return _to_read(db, user, profile)


def get_engine_profile(db: Session, user: User) -> ProfileRead | None:
    """The profile as the ENGINES must see it.

    Every engine consumer (targets, recommendations, meal plans, dashboard,
    food search) reads through this one function, so anything that widens the
    user's restrictions - such as report-confirmed concerns - is applied in a
    single place and can never be bypassed by one feature.
    """
    profile = get_profile(db, user)
    if profile is None:
        return None
    adds_conditions, adds_allergens = report_restrictions(db, user)
    if not adds_conditions and not adds_allergens:
        return profile
    return profile.model_copy(update={
        "conditions": sorted(set(profile.conditions) | adds_conditions),
        "allergies": sorted(set(profile.allergies) | adds_allergens),
    })


def report_restrictions(db: Session, user: User) -> tuple[set[str], set[str]]:
    """(conditions, allergens) added by report concerns the user ticked."""
    from app.rules.report_concerns import CONCERNS
    from app.services.medical_service import included_concern_keys

    conditions: set[str] = set()
    allergens: set[str] = set()
    for key in included_concern_keys(db, user):
        rule = CONCERNS.get(key)
        if rule is None:
            continue
        if rule.condition:
            conditions.add(rule.condition)
        if rule.allergen:
            allergens.add(rule.allergen)
    return conditions, allergens


def report_adjustment_notes(db: Session, user: User) -> list[str]:
    """Plain-language list of what confirmed report concerns change."""
    from app.rules.report_concerns import CONCERNS
    from app.services.medical_service import included_concern_keys

    return [
        f"From your report: {CONCERNS[k].title.lower()} - {CONCERNS[k].diet_change[0].lower()}{CONCERNS[k].diet_change[1:]}"
        for k in included_concern_keys(db, user) if k in CONCERNS and CONCERNS[k].adjustable
    ]


def upsert_profile(db: Session, user: User, payload: ProfileUpsert) -> ProfileRead:
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))

    fields = payload.model_dump(exclude={"conditions", "allergies", "dislikes"})
    # `dislikes` (list) is stored as a comma-separated string column.
    fields["dislikes_csv"] = ",".join(
        d.strip() for d in payload.dislikes if d.strip()
    )
    if profile is None:
        profile = Profile(user_id=user.id, **fields)
        db.add(profile)
    else:
        for key, value in fields.items():
            setattr(profile, key, value)

    # Replace conditions & allergies with the submitted sets.
    db.execute(delete(HealthCondition).where(HealthCondition.user_id == user.id))
    db.execute(delete(Allergy).where(Allergy.user_id == user.id))
    db.add_all(
        [HealthCondition(user_id=user.id, condition_key=c) for c in payload.conditions]
    )
    db.add_all([Allergy(user_id=user.id, allergen_key=a) for a in payload.allergies])

    # First completed profile marks onboarding done.
    user.onboarding_complete = True

    db.commit()
    db.refresh(profile)
    db.refresh(user)
    return _to_read(db, user, profile)


def _to_read(db: Session, user: User, profile: Profile) -> ProfileRead:
    conditions = list(
        db.scalars(
            select(HealthCondition.condition_key).where(
                HealthCondition.user_id == user.id
            )
        )
    )
    allergies = list(
        db.scalars(select(Allergy.allergen_key).where(Allergy.user_id == user.id))
    )
    return ProfileRead(
        age=profile.age,
        sex=profile.sex,
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        goal=profile.goal,
        activity_level=profile.activity_level,
        dietary_preference=profile.dietary_preference,
        meals_per_day=profile.meals_per_day,
        sleep_hours=profile.sleep_hours,
        water_baseline_ml=profile.water_baseline_ml,
        work_pattern=profile.work_pattern,
        conditions=sorted(conditions),
        allergies=sorted(allergies),
        health_notes=profile.health_notes,
        region=profile.region,
        cuisine=profile.cuisine or "no_preference",
        goal_secondary=profile.goal_secondary,
        concern=profile.concern,
        concern_note=profile.concern_note,
        dislikes=[d for d in (profile.dislikes_csv or "").split(",") if d],
        onboarding_complete=user.onboarding_complete,
    )
