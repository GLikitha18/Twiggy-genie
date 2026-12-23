from datetime import datetime, timezone
import uuid

import jwt
from exceptiongroup import BaseExceptionGroup
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.auth import TOKEN_ALGORITHM, TOKEN_SECRET, bearer, create_token, get_current_user, hash_password, verify_password
from backend.app.agent import respond_to_chat
from backend.app.database import get_db
from backend.app.models import Order, Restaurant, RevokedToken, User
from backend.app.schemas import (
    CartAddInput, CartUpdateInput, ChatInput, LoginInput, PlaceOrderInput, ProfileInput,
    ProfileUpdate, RestaurantOut, SignupInput,
)
from backend.app.services.cart import (
    add_cart_item, delete_cart_item as delete_cart_item_service,
    update_cart_item as update_cart_item_service,
)
from backend.app.services.catalog import get_restaurant_menu, search_restaurants as find_restaurants
from backend.app.services.orders import (
    cart_view, cancel_order, invalidate_confirmations, order_view,
    place_order, preview_order,
)


router = APIRouter()


def user_profile(user: User):
    return {
        "id": user.id, "name": user.name, "email": user.email, "address": user.address,
        "city": user.city, "diet": user.diet, "allergens": user.allergens,
        "budget": user.default_budget, "lat": user.lat, "lng": user.lng,
    }


def apply_profile(user: User, profile):
    user.name = profile.name or user.name
    user.address = profile.address
    user.city = profile.city
    user.diet = profile.diet
    user.allergens = profile.allergens
    user.default_budget = profile.budget
    user.lat = profile.lat
    user.lng = profile.lng


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(data: SignupInput, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(email=email, name=data.name or "Twiggy Genie User", password_hash=hash_password(data.password),
                city=data.city, diet=data.diet, allergens=data.allergens, default_budget=data.budget,
                address=data.address, lat=data.lat, lng=data.lng)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_token(user), "profile": user_profile(user)}


@router.post("/login")
def login(data: LoginInput, db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email) == data.email.lower()).first()
    if user is None or user.password_hash is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    return {"token": create_token(user), "profile": user_profile(user)}


@router.post("/logout")
def logout(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="A valid bearer token is required.")
    try:
        payload = jwt.decode(credentials.credentials, TOKEN_SECRET, algorithms=[TOKEN_ALGORITHM])
        token_id = payload["jti"]
        expires_at = datetime.fromtimestamp(payload["exp"], timezone.utc)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="The bearer token is invalid or expired.")
    if db.get(RevokedToken, token_id) is None:
        db.add(RevokedToken(token_id=token_id, expires_at=expires_at))
        db.commit()
    return {"message": "Logged out."}


@router.post("/eval/token")
def eval_token(profile: ProfileInput, db: Session = Depends(get_db)):
    user = User(
        email=f"eval-{uuid.uuid4()}@twiggy.local",
        name=profile.name or "Evaluation User",
        city=profile.city, diet=profile.diet, allergens=profile.allergens,
        default_budget=profile.budget, address=profile.address, lat=profile.lat, lng=profile.lng,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_token(user)}


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user)):
    return user_profile(user)


@router.put("/profile")
def update_profile(data: ProfileUpdate, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    changes = data.model_dump(exclude_unset=True)
    if ("lat" in changes) != ("lng" in changes):
        raise HTTPException(status_code=422, detail="lat and lng must be updated together.")
    mapping = {"budget": "default_budget"}
    for key, value in changes.items():
        setattr(user, mapping.get(key, key), value)
    invalidate_confirmations(db, user)
    db.commit()
    db.refresh(user)
    return user_profile(user)


@router.post("/chat")
async def chat(
    data: ChatInput,
    user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="A valid bearer token is required.")
    try:
        return await respond_to_chat(
            user,
            credentials.credentials,
            data.message,
            [item.model_dump() for item in data.history],
            data.confirm_order,
            data.high_value_confirmed,
        )
    except BaseExceptionGroup as error:
        for nested in error.exceptions:
            if isinstance(nested, HTTPException):
                raise nested
            if isinstance(nested, BaseExceptionGroup):
                for deeper in nested.exceptions:
                    if isinstance(deeper, HTTPException):
                        raise deeper
        raise


@router.get("/restaurants")
def search_restaurants(
    city: str = Query(..., min_length=1),
    cuisine: str = None,
    dish_name: str = Query(None, min_length=1, max_length=100),
    diet: str = None,
    max_price: int = Query(None, ge=0, description="Maximum dish price in whole Indian rupees (INR)."),
    min_rating: float = Query(None, ge=0, le=5),
    max_spice: int = Query(None, ge=0, le=5),
    allergen: str = None,
    max_eta: int = Query(None, ge=1),
    lat: float = Query(None, ge=-90, le=90),
    lng: float = Query(None, ge=-180, le=180),
    db: Session = Depends(get_db),
):
    return find_restaurants(
        db, city, cuisine, diet, max_price, min_rating, max_spice,
        [a for a in (allergen or "").split(",") if a.strip()], max_eta, lat, lng,
        dish_name=dish_name,
    )


@router.get("/restaurants/{restaurant_id}")
def get_restaurant(restaurant_id: str, db: Session = Depends(get_db)):
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found.")
    return RestaurantOut.model_validate(restaurant)


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str, db: Session = Depends(get_db)):
    return get_restaurant_menu(db, restaurant_id)


@router.post("/cart/add")
def add_to_cart(data: CartAddInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return add_cart_item(db, user, data.dish_id, data.quantity)


@router.get("/cart")
def view_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return cart_view(db, user)


@router.put("/cart/items/{item_id}")
def update_cart_item(item_id: int, data: CartUpdateInput, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    return update_cart_item_service(db, user, item_id, data.quantity)


@router.delete("/cart/items/{item_id}")
def delete_cart_item(item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return delete_cart_item_service(db, user, item_id)


@router.post("/orders/preview")
def create_order_preview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return preview_order(db, user)


@router.post("/orders/place")
def create_order(data: PlaceOrderInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = place_order(db, user, data.confirmation_id, data.high_value_confirmed)
    return order_view(order)


@router.get("/orders")
def list_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = db.query(Order).filter(Order.user_id == user.id).order_by(Order.created_at.desc()).all()
    return [order_view(order) for order in orders]


def owned_order(order_id: str, user: User, db: Session):
    order = db.query(Order).filter_by(id=order_id, user_id=user.id).first()
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return order


@router.get("/orders/{order_id}")
def get_order(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return order_view(owned_order(order_id, user, db))


@router.post("/orders/{order_id}/cancel")
def cancel_order_endpoint(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return order_view(cancel_order(db, owned_order(order_id, user, db)))
