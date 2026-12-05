"""Pantry service: CRUD + matching dataset foods to pantry entries."""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engines.food_repository import load_foods
from app.models.mealplan import PantryItem
from app.models.user import User


def list_items(db: Session, user: User) -> list[PantryItem]:
    return list(
        db.scalars(
            select(PantryItem).where(PantryItem.user_id == user.id).order_by(PantryItem.name)
        )
    )


_WORD = re.compile(r"[a-z]+")
# Generic words that should never decide a match on their own.
_STOP = {"cooked", "plain", "boiled", "fresh", "raw", "whole", "of", "and", "with"}


# Everyday pantry words -> the dataset food they most often mean. Checked first.
_ALIASES = {
    "rice": "f001", "chawal": "f001", "milk": "f028", "doodh": "f028",
    "bread": "f009", "atta": "f003", "wheat flour": "f003", "chapati": "f003",
    "roti": "f003", "chicken": "f036", "egg": "f033", "eggs": "f033",
    "anda": "f033", "soya": "f022", "soya chunks": "f022", "dahi": "f026",
    "curd": "f026", "yogurt": "f027", "oats": "f005", "dal": "f015",
    "aloo": "f055", "potato": "f055", "potatoes": "f055", "fish": "f038",
}


def _words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def _variants(word: str) -> set[str]:
    """Simple singular forms: eggs -> egg, tomatoes -> tomato, curries -> curry."""
    out = {word}
    if word.endswith("ies") and len(word) > 4:
        out.add(word[:-3] + "y")
    if word.endswith("es") and len(word) > 3:
        out.add(word[:-2])
    if word.endswith("s") and len(word) > 2:
        out.add(word[:-1])
    return out


def _match_food_id(name: str) -> str | None:
    """Best-effort link of a free-text pantry name to a dataset food id.

    Matches on WHOLE WORDS (so "oil" can't match "Boiled egg"), tolerates
    plurals ("eggs", "tomatoes"), and prefers the food whose name has the
    fewest extra words (so "paneer" -> "Paneer", not "Low-fat paneer").
    """
    alias = _ALIASES.get(" ".join(_words(name)))
    if alias:
        return alias
    query = [w for w in _words(name) if w not in _STOP] or _words(name)
    if not query:
        return None
    best: tuple[int, int, str] | None = None
    for f in load_foods():
        food_words = set(_words(f.name))
        if not all(_variants(q) & food_words for q in query):
            continue
        extra = len(food_words - _STOP - set().union(*(_variants(q) for q in query)))
        key = (extra, len(f.name), f.id)
        if best is None or key < best:
            best = key
    if best:
        return best[2]
    # Fallback: match on the head noun ("basmati rice" -> rice, "toned milk" -> milk).
    if len(query) > 1:
        return _match_food_id(query[-1])
    return None


def add_item(
    db: Session, user: User, *, name: str, quantity: float | None, unit: str
) -> PantryItem:
    item = PantryItem(
        user_id=user.id, name=name.strip(), quantity=quantity,
        unit=unit.strip(), food_id=_match_food_id(name),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_item(
    db: Session, user: User, item_id: int, *, name: str | None,
    quantity: float | None, unit: str | None,
) -> PantryItem | None:
    item = db.scalar(
        select(PantryItem).where(PantryItem.id == item_id, PantryItem.user_id == user.id)
    )
    if item is None:
        return None
    if name is not None:
        item.name = name.strip()
        item.food_id = _match_food_id(name)
    if quantity is not None:
        item.quantity = quantity
    if unit is not None:
        item.unit = unit.strip()
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, user: User, item_id: int) -> bool:
    item = db.scalar(
        select(PantryItem).where(PantryItem.id == item_id, PantryItem.user_id == user.id)
    )
    if item is None:
        return False
    db.delete(item)
    db.commit()
    return True


def pantry_food_ids(db: Session, user: User) -> set[str]:
    return {
        fid for fid in db.scalars(
            select(PantryItem.food_id).where(
                PantryItem.user_id == user.id, PantryItem.food_id.is_not(None)
            )
        )
    }
