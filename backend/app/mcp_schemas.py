from typing import List, Optional

from pydantic import BaseModel

from backend.app.schemas import DishOut, RestaurantOut


class DishSearchOut(DishOut):
    estimated_eta_minutes: Optional[int] = None


class RestaurantSearchItem(BaseModel):
    restaurant: RestaurantOut
    matching_dishes: List[DishSearchOut]
    estimated_eta_minutes: Optional[int] = None


class SearchRestaurantsOutput(BaseModel):
    restaurants: List[RestaurantSearchItem]
    count: int


class MenuOutput(BaseModel):
    restaurant: RestaurantOut
    dishes: List[DishOut]


class CartItemOutput(BaseModel):
    item_id: int
    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    quantity: int
    unit_price: int
    line_total: int


class CartOutput(BaseModel):
    items: List[CartItemOutput]
    total: int
    currency: str


class PreviewItemOutput(BaseModel):
    dish_name: str
    quantity: int
    unit_price: int
    line_total: int


class OrderPreviewOutput(BaseModel):
    confirmation_id: str
    expires_at: str
    restaurant_name: str
    items: List[PreviewItemOutput]
    subtotal: int
    taxes: Optional[int] = None
    delivery_fee: Optional[int] = None
    total: int
    currency: str
    pricing_note: str
    eta_minutes: Optional[int]
    eta_note: Optional[str]
    requires_high_value_confirmation: bool


class OrderItemOutput(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int


class OrderEventOutput(BaseModel):
    status: str
    created_at: str


class OrderOutput(BaseModel):
    id: str
    status: str
    subtotal: int
    total: int
    currency: str
    pricing_note: str
    eta_minutes: Optional[int]
    created_at: str
    items: List[OrderItemOutput]
    history: List[OrderEventOutput]
