from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


DIETS = {"veg", "jain", "eggetarian", "nonveg"}


class ProfileInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    address: Optional[str] = Field(default=None, max_length=500)
    city: str = Field(min_length=1, max_length=100)
    diet: str
    allergens: List[str]
    budget: Optional[int] = Field(
        default=None, ge=1, description="Default food budget in whole Indian rupees (INR).",
    )
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def valid_diet(self):
        if self.diet not in DIETS:
            raise ValueError(f"diet must be one of {', '.join(sorted(DIETS))}")
        if (self.lat is None) != (self.lng is None):
            raise ValueError("lat and lng must be supplied together")
        return self


class SignupInput(ProfileInput):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginInput(BaseModel):
    email: EmailStr
    password: str


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    address: Optional[str] = Field(default=None, max_length=500)
    city: Optional[str] = Field(default=None, min_length=1, max_length=100)
    diet: Optional[str] = None
    allergens: Optional[List[str]] = None
    budget: Optional[int] = Field(
        default=None, ge=1, description="Default food budget in whole Indian rupees (INR).",
    )
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def valid_profile(self):
        if self.diet is not None and self.diet not in DIETS:
            raise ValueError(f"diet must be one of {', '.join(sorted(DIETS))}")
        return self


class CartAddInput(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=50)


class CartUpdateInput(BaseModel):
    quantity: int = Field(ge=1, le=50)


class PlaceOrderInput(BaseModel):
    confirmation_id: str
    high_value_confirmed: bool = False


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: List[ChatMessage] = Field(default_factory=list, max_length=20)
    confirm_order: bool = False
    high_value_confirmed: bool = False


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    city: str
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int


class DishOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: List[str]
    price: int
    prep_minutes: int
    rating: float
