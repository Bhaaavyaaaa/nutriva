"""
Food repository: loads and validates the curated dataset once, at import.

Keeps file I/O out of the recommendation engine so that engine stays a pure
function of (foods, profile, targets).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "foods.json"


@dataclass(frozen=True)
class Food:
    id: str
    name: str
    calories: float
    protein: float
    carbohydrates: float
    fat: float
    fiber: float
    serving_size: str
    serving_grams: int
    dietary_type: str  # veg | nonveg | vegan | egg
    allergens: tuple[str, ...]
    tags: tuple[str, ...]


@lru_cache
def load_foods() -> list[Food]:
    raw = json.loads(_DATA_FILE.read_text(encoding="utf-8"))
    foods: list[Food] = []
    for item in raw:
        foods.append(
            Food(
                id=item["id"],
                name=item["name"],
                calories=float(item["calories"]),
                protein=float(item["protein"]),
                carbohydrates=float(item["carbohydrates"]),
                fat=float(item["fat"]),
                fiber=float(item["fiber"]),
                serving_size=item["serving_size"],
                serving_grams=int(item.get("serving_grams", 100)),
                dietary_type=item["dietary_type"],
                allergens=tuple(item.get("allergens", [])),
                tags=tuple(item.get("tags", [])),
            )
        )
    return foods
