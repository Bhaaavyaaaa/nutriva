"""
Tracking + recovery models (spec §18, §31).

FoodLog / WaterLog: what the user actually consumed on a given date. Macro
values are snapshotted at log time (servings x food macros) so history stays
correct even if the dataset changes.

RecoveryEvent: a persisted Adaptive Recovery allocation - a nutrient deficit
from a past day spread across upcoming days. Persisted so the adaptation is
stable across requests and days (spec §16).
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.mixins import TimestampMixin


class FoodLog(Base, TimestampMixin):
    __tablename__ = "food_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    food_id: Mapped[str] = mapped_column(String(16))
    food_name: Mapped[str] = mapped_column(String(120))  # snapshot
    meal: Mapped[str] = mapped_column(String(16), default="snack")  # breakfast|lunch|dinner|snack
    servings: Mapped[float] = mapped_column(Float, default=1.0)
    log_date: Mapped[dt.date] = mapped_column(Date, index=True)

    # Snapshotted totals for this log entry (servings already applied).
    calories: Mapped[float] = mapped_column(Float, default=0)
    protein: Mapped[float] = mapped_column(Float, default=0)
    carbs: Mapped[float] = mapped_column(Float, default=0)
    fat: Mapped[float] = mapped_column(Float, default=0)
    fiber: Mapped[float] = mapped_column(Float, default=0)


class WaterLog(Base, TimestampMixin):
    __tablename__ = "water_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    amount_ml: Mapped[int] = mapped_column(Integer)
    log_date: Mapped[dt.date] = mapped_column(Date, index=True)


class RecoveryEvent(Base, TimestampMixin):
    __tablename__ = "recovery_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    nutrient: Mapped[str] = mapped_column(String(16))  # protein|calories
    origin_date: Mapped[dt.date] = mapped_column(Date)  # the day the deficit occurred
    deficit: Mapped[float] = mapped_column(Float)
    # JSON string: {"2026-09-21": 10, "2026-09-22": 10, ...}
    allocations_json: Mapped[str] = mapped_column(Text, default="{}")
    window_days: Mapped[int] = mapped_column(Integer, default=3)
    status: Mapped[str] = mapped_column(String(16), default="active")  # active|expired


class FavoriteFood(Base, TimestampMixin):
    """A food the user starred for one-tap logging."""

    __tablename__ = "favorite_foods"
    __table_args__ = (UniqueConstraint("user_id", "food_id", name="uq_user_favorite"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    food_id: Mapped[str] = mapped_column(String(16))
