import hashlib
import json
import math
import re
from typing import Iterable, Optional

from fastapi import HTTPException

from backend.app.models import Dish, Restaurant, User


ALLERGEN_ALIASES = {"peanuts": "peanut", "tree nuts": "tree_nut", "tree-nut": "tree_nut"}


def normalized_allergens(values: Iterable[str]) -> set:
    result = set()
    for value in values:
        label = re.sub(r"\s+", " ", value.strip().lower())
        result.add(ALLERGEN_ALIASES.get(label, label))
    return result


def validate_dish_for_user(user: User, dish: Dish) -> None:
    allowed = {
        "veg": {"veg"},
        "jain": {"veg"},
        "eggetarian": {"veg", "egg"},
        "nonveg": {"veg", "egg", "nonveg"},
    }.get(user.diet)
    if allowed is None or dish.veg_type not in allowed:
        raise HTTPException(status_code=422, detail="This dish does not match your dietary profile.")
    if user.diet == "jain" and not dish.jain_friendly:
        raise HTTPException(status_code=422, detail="This dish is not marked Jain-friendly.")
    unsafe = normalized_allergens(user.allergens).intersection(normalized_allergens(dish.allergens))
    if unsafe:
        raise HTTPException(status_code=422, detail=f"This dish contains a restricted allergen: {', '.join(sorted(unsafe))}.")


def distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lam = math.radians(lng2 - lng1)
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lam / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def delivery_eta(restaurant: Restaurant, user: User, prep_minutes: int) -> Optional[int]:
    if user.lat is None or user.lng is None:
        return None
    travel_minutes = math.ceil(distance_km(restaurant.lat, restaurant.lng, user.lat, user.lng) / 20 * 60)
    return prep_minutes + travel_minutes


def cart_fingerprint(items) -> str:
    payload = sorted((item.dish_id, item.quantity) for item in items)
    return hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode("utf-8")).hexdigest()
