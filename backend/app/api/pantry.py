"""Pantry routes (V2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.mealplan import PantryItemIn, PantryItemOut, PantryItemUpdate
from app.services import pantry_service

router = APIRouter(prefix="/pantry", tags=["pantry"])


def _out(item) -> PantryItemOut:
    return PantryItemOut(
        id=item.id, name=item.name, quantity=item.quantity, unit=item.unit,
        food_id=item.food_id, matched=item.food_id is not None,
    )


@router.get("", response_model=list[PantryItemOut])
def list_pantry(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return [_out(i) for i in pantry_service.list_items(db, current_user)]


@router.post("", response_model=PantryItemOut, status_code=status.HTTP_201_CREATED)
def add_pantry(
    payload: PantryItemIn,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Name is required.")
    return _out(pantry_service.add_item(
        db, current_user, name=payload.name, quantity=payload.quantity, unit=payload.unit
    ))


@router.put("/{item_id}", response_model=PantryItemOut)
def update_pantry(
    item_id: int, payload: PantryItemUpdate,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    item = pantry_service.update_item(
        db, current_user, item_id, name=payload.name,
        quantity=payload.quantity, unit=payload.unit,
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Pantry item not found.")
    return _out(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pantry(
    item_id: int,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    if not pantry_service.delete_item(db, current_user, item_id):
        raise HTTPException(status_code=404, detail="Pantry item not found.")
