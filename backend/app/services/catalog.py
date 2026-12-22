import math
import re
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from backend.app.guardrails import distance_km, normalized_allergens
from backend.app.models import Dish, Restaurant, User
from backend.app.schemas import DishOut, RestaurantOut


DISH_NAME_DESCRIPTORS = {"dum"}


def _dish_name_terms(value: str) -> set:
    return set(re.findall(r"[a-z0-9]+", value.casefold()))


def search_restaurants(
    db: Session,
    city: str,
    cuisine: Optional[str] = None,
    diet: Optional[str] = None,
    max_price: Optional[int] = None,
    min_rating: Optional[float] = None,
    max_spice: Optional[int] = None,
    allergens=None,
    max_eta: Optional[int] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    user: Optional[User] = None,
    dish_name: Optional[str] = None,
):
    if not city.strip():
        raise HTTPException(status_code=422, detail="city must not be empty.")
    if max_eta is not None and (lat is None or lng is None):
        raise HTTPException(status_code=422, detail="lat and lng are required to filter by delivery ETA.")
    if (lat is None) != (lng is None):
        raise HTTPException(status_code=422, detail="lat and lng must be supplied together.")
    if max_price is not None and max_price < 0:
        raise HTTPException(status_code=422, detail="max_price must be zero or greater.")
    if min_rating is not None and not 0 <= min_rating <= 5:
        raise HTTPException(status_code=422, detail="min_rating must be between 0 and 5.")
    if max_spice is not None and not 0 <= max_spice <= 5:
        raise HTTPException(status_code=422, detail="max_spice must be between 0 and 5.")
    if max_eta is not None and max_eta < 1:
        raise HTTPException(status_code=422, detail="max_eta must be at least one minute.")
    normalized_dish_name = None
    dish_name_terms = set()
    if dish_name is not None:
        normalized_dish_name = dish_name.strip().casefold()
        if not normalized_dish_name:
            raise HTTPException(status_code=422, detail="dish_name must not be empty.")
        dish_name_terms = _dish_name_terms(normalized_dish_name)
        dish_name_terms.difference_update(DISH_NAME_DESCRIPTORS)
    query = db.query(Restaurant).options(joinedload(Restaurant.dishes)).filter(
        func.lower(Restaurant.city) == city.lower(), Restaurant.is_open.is_(True)
    )
    if cuisine:
        query = query.filter(func.lower(Restaurant.cuisine) == cuisine.lower())
    restaurants = query.all()
    requested_allergens = normalized_allergens(allergens or [])
    allowed_by_diet = {
        "veg": {"veg"},
        "jain": {"veg"},
        "eggetarian": {"veg", "egg"},
        "nonveg": {"veg", "egg", "nonveg"},
    }
    active_diet = diet.lower() if diet else None
    if active_diet is not None and active_diet not in allowed_by_diet:
        raise HTTPException(status_code=422, detail="diet must be veg, jain, eggetarian, or nonveg.")
    jain_only = active_diet == "jain"
    if user is not None:
        requested_allergens.update(normalized_allergens(user.allergens))
        profile_diet = user.diet.lower()
        if profile_diet not in allowed_by_diet:
            raise HTTPException(status_code=422, detail="The user's dietary profile is invalid.")
        active_diet = profile_diet if active_diet is None else active_diet
        allowed_by_diet[active_diet] = allowed_by_diet[active_diet].intersection(allowed_by_diet[profile_diet])
        jain_only = jain_only or profile_diet == "jain"
    allowed_types = allowed_by_diet.get(active_diet) if active_diet else None
    result = []
    for restaurant in restaurants:
        dishes = restaurant.dishes
        if allowed_types is not None:
            dishes = [d for d in dishes if d.veg_type in allowed_types and (not jain_only or d.jain_friendly)]
        if normalized_dish_name:
            if dish_name_terms:
                dishes = [
                    d for d in dishes
                    if dish_name_terms.issubset(_dish_name_terms(d.name))
                ]
            else:
                dishes = [d for d in dishes if normalized_dish_name in d.name.casefold()]
        if requested_allergens:
            dishes = [d for d in dishes if not requested_allergens.intersection(normalized_allergens(d.allergens))]
        dishes = [d for d in dishes if (max_price is None or d.price <= max_price)
                  and (max_spice is None or d.spice_level <= max_spice)]
        if min_rating is not None and restaurant.rating < min_rating:
            continue
        if not dishes:
            continue
        travel_minutes = None
        if lat is not None and lng is not None:
            travel_minutes = math.ceil(distance_km(restaurant.lat, restaurant.lng, lat, lng) / 20 * 60)
        if max_eta is not None:
            dishes = [d for d in dishes if d.prep_minutes + travel_minutes <= max_eta]
            if not dishes:
                continue
        eta = max((d.prep_minutes + travel_minutes for d in dishes), default=None) if travel_minutes is not None else None
        result.append({
            "restaurant": RestaurantOut.model_validate(restaurant).model_dump(),
            "matching_dishes": [
                {**DishOut.model_validate(d).model_dump(),
                 "estimated_eta_minutes": d.prep_minutes + travel_minutes if travel_minutes is not None else None}
                for d in dishes[:10]
            ],
            "estimated_eta_minutes": eta,
        })
    return {"restaurants": result, "count": len(result)}


def get_restaurant_menu(db: Session, restaurant_id: str):
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found.")
    dishes = db.query(Dish).filter(Dish.restaurant_id == restaurant_id).order_by(Dish.id).all()
    return {
        "restaurant": RestaurantOut.model_validate(restaurant).model_dump(),
        "dishes": [DishOut.model_validate(dish).model_dump() for dish in dishes],
    }
