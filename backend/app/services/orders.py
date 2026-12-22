import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.guardrails import cart_fingerprint, delivery_eta, validate_dish_for_user
from backend.app.models import CartItem, Dish, Order, OrderConfirmation, OrderEvent, OrderItem, Restaurant, User


ORDER_STATES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


def get_cart(db: Session, user: User):
    return db.query(CartItem).filter(CartItem.user_id == user.id).all()


def invalidate_confirmations(db: Session, user: User) -> None:
    db.query(OrderConfirmation).filter(
        OrderConfirmation.user_id == user.id,
        OrderConfirmation.used.is_(False),
    ).update({"used": True}, synchronize_session=False)


def cart_view(db: Session, user: User):
    rows = get_cart(db, user)
    total = sum(row.quantity * row.dish.price for row in rows)
    return {
        "items": [
            {
                "item_id": row.id,
                "dish_id": row.dish_id,
                "dish_name": row.dish.name,
                "restaurant_id": row.dish.restaurant_id,
                "restaurant_name": row.dish.restaurant.name,
                "quantity": row.quantity,
                "unit_price": row.dish.price,
                "line_total": row.quantity * row.dish.price,
            }
            for row in rows
        ],
        "total": total,
        "currency": "INR",
    }


def ensure_orderable_cart(db: Session, user: User, rows):
    if not rows:
        raise HTTPException(status_code=409, detail="Your cart is empty.")
    restaurant_ids = {row.dish.restaurant_id for row in rows}
    if len(restaurant_ids) != 1:
        raise HTTPException(status_code=409, detail="A cart can contain dishes from one restaurant only.")
    for row in rows:
        restaurant = row.dish.restaurant
        if not restaurant.is_open:
            raise HTTPException(status_code=409, detail=f"{restaurant.name} is currently closed.")
        validate_dish_for_user(user, row.dish)
    total = sum(row.quantity * row.dish.price for row in rows)
    if user.default_budget is not None and total > user.default_budget:
        raise HTTPException(status_code=422, detail=f"Cart total ₹{total} exceeds your budget of ₹{user.default_budget}.")
    return total, rows[0].dish.restaurant


def preview_order(db: Session, user: User):
    rows = get_cart(db, user)
    total, restaurant = ensure_orderable_cart(db, user, rows)
    prep = max(row.dish.prep_minutes for row in rows)
    eta = delivery_eta(restaurant, user, prep)
    confirmation_ttl = max(1, int(os.getenv("CONFIRMATION_TTL_MINUTES", "5")))
    confirmation = OrderConfirmation(
        id=str(uuid4()),
        user_id=user.id,
        cart_fingerprint=cart_fingerprint(rows),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=confirmation_ttl),
        used=False,
    )
    db.add(confirmation)
    db.commit()
    return {
        "confirmation_id": confirmation.id,
        "expires_at": confirmation.expires_at.isoformat(),
        "restaurant_name": restaurant.name,
        "items": [
            {"dish_name": row.dish.name, "quantity": row.quantity, "unit_price": row.dish.price,
             "line_total": row.quantity * row.dish.price}
            for row in rows
        ],
        "subtotal": total,
        "taxes": None,
        "delivery_fee": None,
        "total": total,
        "currency": "INR",
        "pricing_note": "Total is the food subtotal. Taxes and delivery charges are not configured or included.",
        "eta_minutes": eta,
        "eta_note": None if eta is not None else "Add delivery latitude and longitude to your profile to calculate an ETA.",
        "requires_high_value_confirmation": total > 2000,
    }


def place_order(db: Session, user: User, confirmation_id: str, high_value_confirmed: bool = False):
    confirmation = db.get(OrderConfirmation, confirmation_id)
    now = datetime.now(timezone.utc)
    if confirmation is None or confirmation.user_id != user.id:
        raise HTTPException(status_code=403, detail="This confirmation is invalid for your account.")
    expires_at = confirmation.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if confirmation.used or expires_at <= now:
        raise HTTPException(status_code=409, detail="This confirmation has expired or has already been used.")
    rows = get_cart(db, user)
    total, restaurant = ensure_orderable_cart(db, user, rows)
    if cart_fingerprint(rows) != confirmation.cart_fingerprint:
        raise HTTPException(status_code=409, detail="The cart changed after preview; preview the order again.")
    if total > 2000 and not high_value_confirmed:
        raise HTTPException(status_code=409, detail="Orders above ₹2,000 require explicit additional confirmation.")

    order_id = str(uuid4())
    prep = max(row.dish.prep_minutes for row in rows)
    eta = delivery_eta(restaurant, user, prep)
    order = Order(id=order_id, user_id=user.id, total=total, status=ORDER_STATES[0], eta_minutes=eta,
                  created_at=now)
    db.add(order)
    db.flush()
    db.add(OrderEvent(order_id=order_id, status=ORDER_STATES[0], created_at=now))
    for row in rows:
        db.add(OrderItem(order_id=order_id, dish_id=row.dish_id, dish_name=row.dish.name,
                         quantity=row.quantity, unit_price=row.dish.price))
    confirmation.used = True
    db.query(CartItem).filter(CartItem.user_id == user.id).delete(synchronize_session=False)
    db.commit()
    db.refresh(order)
    return order


def order_view(order: Order):
    return {
        "id": order.id,
        "status": order.status,
        "subtotal": order.total,
        "total": order.total,
        "currency": "INR",
        "pricing_note": "Total is the food subtotal. Taxes and delivery charges are not configured or included.",
        "eta_minutes": order.eta_minutes,
        "created_at": order.created_at.isoformat(),
        "items": [
            {"dish_id": item.dish_id, "dish_name": item.dish_name, "quantity": item.quantity,
             "unit_price": item.unit_price}
            for item in order.items
        ],
        "history": [{"status": event.status, "created_at": event.created_at.isoformat()} for event in order.events],
    }


def cancel_order(db: Session, order: Order):
    if order.status not in {"PLACED", "ACCEPTED"}:
        raise HTTPException(status_code=409, detail="This order can no longer be cancelled.")
    now = datetime.now(timezone.utc)
    order.status = "CANCELLED"
    db.add(OrderEvent(order_id=order.id, status="CANCELLED", created_at=now))
    db.commit()
    db.refresh(order)
    return order
