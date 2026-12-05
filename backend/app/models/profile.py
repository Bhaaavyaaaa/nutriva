"""
Profile and related models.

- Profile is 1:1 with User (the anthropometrics + goals + lifestyle).
- HealthCondition / Allergy are 1:N with User (a user can have several of each).
  Each stores a catalog *key* (validated against app.rules.catalog), not free
  text, so downstream engines can rely on a closed vocabulary.

All three FK to users.id and cascade-delete with the user.
"""

from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin


class Profile(Base, TimestampMixin):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True
    )

    # Basics
    age: Mapped[int] = mapped_column(Integer)
    sex: Mapped[str] = mapped_column(String(16))
    height_cm: Mapped[float] = mapped_column(Float)
    weight_kg: Mapped[float] = mapped_column(Float)

    # Goal & activity
    goal: Mapped[str] = mapped_column(String(24))
    activity_level: Mapped[str] = mapped_column(String(24))
    dietary_preference: Mapped[str] = mapped_column(String(24))

    # Lifestyle
    meals_per_day: Mapped[int] = mapped_column(Integer, default=3)
    sleep_hours: Mapped[float] = mapped_column(Float, default=7.0)
    water_baseline_ml: Mapped[int] = mapped_column(Integer, default=2000)
    work_pattern: Mapped[str] = mapped_column(String(24), default="desk")

    # --- V2 additions (all optional; safe defaults) ---
    region: Mapped[str | None] = mapped_column(String(80), nullable=True)
    cuisine: Mapped[str] = mapped_column(String(24), default="no_preference")
    goal_secondary: Mapped[str | None] = mapped_column(String(24), nullable=True)
    concern: Mapped[str | None] = mapped_column(String(24), nullable=True)
    concern_note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    # comma-separated food names the user dislikes / avoids
    dislikes_csv: Mapped[str] = mapped_column(Text, default="")

    health_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    user = relationship("User", backref="profile")


class HealthCondition(Base, TimestampMixin):
    __tablename__ = "health_conditions"
    __table_args__ = (UniqueConstraint("user_id", "condition_key", name="uq_user_condition"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    condition_key: Mapped[str] = mapped_column(String(40))


class Allergy(Base, TimestampMixin):
    __tablename__ = "allergies"
    __table_args__ = (UniqueConstraint("user_id", "allergen_key", name="uq_user_allergen"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    allergen_key: Mapped[str] = mapped_column(String(40))
