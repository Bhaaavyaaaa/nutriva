"""
Model package.

Importing every model here means `Base.metadata` is fully populated by the time
`create_all` runs, regardless of import order elsewhere.
"""

from app.models.user import User  # noqa: F401
from app.models.profile import (  # noqa: F401
    Allergy,
    HealthCondition,
    Profile,
)
from app.models.medical import HealthFinding, MedicalReport, ReportConcern  # noqa: F401
from app.models.tracking import FavoriteFood, FoodLog, RecoveryEvent, WaterLog  # noqa: F401
from app.models.mealplan import (  # noqa: F401
    Meal,
    MealItem,
    MealPlan,
    PantryItem,
)

__all__ = [
    "User",
    "Profile",
    "HealthCondition",
    "Allergy",
    "MedicalReport",
    "HealthFinding",
    "ReportConcern",
    "FoodLog",
    "FavoriteFood",
    "WaterLog",
    "RecoveryEvent",
    "PantryItem",
    "MealPlan",
    "Meal",
    "MealItem",
]
