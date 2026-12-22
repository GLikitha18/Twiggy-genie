from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.guardrails import validate_dish_for_user
from backend.app.models import CartItem, Dish, User
from backend.app.services.orders import cart_view, get_cart, invalidate_confirmations


def add_cart_item(db: Session, user: User, dish_id: str, quantity: int):
    dish = db.get(Dish, dish_id)
    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found.")
    if not dish.restaurant.is_open:
        raise HTTPException(status_code=409, detail="This restaurant is currently closed.")
    validate_dish_for_user(user, dish)
    rows = get_cart(db, user)
    if rows and any(row.dish.restaurant_id != dish.restaurant_id for row in rows):
        raise HTTPException(status_code=409, detail="Remove items from the other restaurant before adding this dish.")
    existing = db.query(CartItem).filter_by(user_id=user.id, dish_id=dish.id).first()
    new_quantity = quantity + (existing.quantity if existing else 0)
    new_total = sum(row.quantity * row.dish.price for row in rows if row.dish_id != dish.id) + new_quantity * dish.price
    if user.default_budget is not None and new_total > user.default_budget:
        raise HTTPException(status_code=422, detail=f"Adding this dish would exceed your budget of ₹{user.default_budget}.")
    invalidate_confirmations(db, user)
    if existing:
        existing.quantity = new_quantity
    else:
        db.add(CartItem(user_id=user.id, dish_id=dish.id, quantity=quantity))
    db.commit()
    return cart_view(db, user)


def update_cart_item(db: Session, user: User, item_id: int, quantity: int):
    item = db.query(CartItem).filter_by(id=item_id, user_id=user.id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Cart item not found.")
    rows = get_cart(db, user)
    total = sum(row.quantity * row.dish.price for row in rows if row.id != item_id) + quantity * item.dish.price
    if user.default_budget is not None and total > user.default_budget:
        raise HTTPException(status_code=422, detail=f"Cart total would exceed your budget of ₹{user.default_budget}.")
    invalidate_confirmations(db, user)
    item.quantity = quantity
    db.commit()
    return cart_view(db, user)


def delete_cart_item(db: Session, user: User, item_id: int):
    item = db.query(CartItem).filter_by(id=item_id, user_id=user.id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Cart item not found.")
    invalidate_confirmations(db, user)
    db.delete(item)
    db.commit()
    return cart_view(db, user)
