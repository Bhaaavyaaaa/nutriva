"""
User account model.

Phase 1 owns authentication only. The health/nutrition tables (Profile,
Allergy, HealthCondition, MedicalReport, FoodLog, RecoveryEvent, ...) are added
in Phase 2 and will relate back to User via `user_id` foreign keys, so that
every query can be scoped to the authenticated user (data isolation).
"""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.mixins import TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    # bcrypt hash - never the plain password.
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    # Flipped to True once onboarding (Phase 2) is complete. Drives the
    # "send new users to onboarding" redirect on the frontend.
    onboarding_complete: Mapped[bool] = mapped_column(default=False, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<User id={self.id} email={self.email!r}>"
