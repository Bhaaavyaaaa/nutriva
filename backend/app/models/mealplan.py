"""Pantry + meal-plan models (V2)."""

from __future__ import annotations

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin


class PantryItem(Base, TimestampMixin):
    __tablename__ = "pantry_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # Optional link to a dataset food (enables pantry-first matching).
    food_id: Mapped[str | None] = mapped_column(String(16), nullable=True)
    name: Mapped[str] = mapped_column(String(120))
    quantity: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(24), default="")


class MealPlan(Base, TimestampMixin):
    __tablename__ = "meal_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    days: Mapped[int] = mapped_column(Integer, default=1)
    pantry_first: Mapped[bool] = mapped_column(Boolean, default=True)

    meals: Mapped[list["Meal"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )


class Meal(Base, TimestampMixin):
    __tablename__ = "meals"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(
        ForeignKey("meal_plans.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    day_index: Mapped[int] = mapped_column(Integer, default=0)
    meal_type: Mapped[str] = mapped_column(String(16))
    time_label: Mapped[str] = mapped_column(String(16), default="")
    name: Mapped[str] = mapped_column(String(160))
    reasons_text: Mapped[str] = mapped_column(Text, default="")  # newline-joined

    plan: Mapped["MealPlan"] = relationship(back_populates="meals")
    items: Mapped[list["MealItem"]] = relationship(
        back_populates="meal", cascade="all, delete-orphan"
    )


class MealItem(Base, TimestampMixin):
    __tablename__ = "meal_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    meal_id: Mapped[int] = mapped_column(
        ForeignKey("meals.id", ondelete="CASCADE"), index=True
    )
    food_id: Mapped[str] = mapped_column(String(16))
    food_name: Mapped[str] = mapped_column(String(120))
    serving_size: Mapped[str] = mapped_column(String(40), default="")
    servings: Mapped[float] = mapped_column(Float, default=1.0)
    from_pantry: Mapped[bool] = mapped_column(Boolean, default=False)

    # Per-1-serving macros snapshot (so quantity edits recompute correctly).
    base_calories: Mapped[float] = mapped_column(Float, default=0)
    base_protein: Mapped[float] = mapped_column(Float, default=0)
    base_carbs: Mapped[float] = mapped_column(Float, default=0)
    base_fat: Mapped[float] = mapped_column(Float, default=0)
    base_fiber: Mapped[float] = mapped_column(Float, default=0)

    meal: Mapped["Meal"] = relationship(back_populates="items")
