from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from backend.app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(320), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False, default="Twiggy Genie User")
    password_hash = Column(String(256), nullable=True)
    address = Column(String(500), nullable=True)
    city = Column(String(100), nullable=False)
    diet = Column(String(20), nullable=False, default="veg")
    allergens = Column(JSON, nullable=False, default=list)
    default_budget = Column(Integer, nullable=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)

    cart_items = relationship("CartItem", cascade="all, delete-orphan")
    orders = relationship("Order", cascade="all, delete-orphan")


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(12), primary_key=True)
    name = Column(String(200), nullable=False)
    city = Column(String(100), nullable=False, index=True)
    cuisine = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    rating = Column(Float, nullable=False)
    open_hours = Column(String(50), nullable=False)
    is_open = Column(Boolean, nullable=False)
    price_band = Column(Integer, nullable=False)

    dishes = relationship("Dish", back_populates="restaurant")


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String(12), primary_key=True)
    restaurant_id = Column(String(12), ForeignKey("restaurants.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    veg_type = Column(String(20), nullable=False, index=True)
    jain_friendly = Column(Boolean, nullable=False)
    spice_level = Column(Integer, nullable=False)
    allergens = Column(JSON, nullable=False, default=list)
    price = Column(Integer, nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float, nullable=False)

    restaurant = relationship("Restaurant", back_populates="dishes")


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("user_id", "dish_id", name="uq_cart_user_dish"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    dish_id = Column(String(12), ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    dish = relationship("Dish")


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String(30), nullable=False, default="PLACED")
    total = Column(Integer, nullable=False)
    eta_minutes = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False)
    items = relationship("OrderItem", cascade="all, delete-orphan")
    events = relationship("OrderEvent", cascade="all, delete-orphan", order_by="OrderEvent.id")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True)
    order_id = Column(String(36), ForeignKey("orders.id"), nullable=False, index=True)
    dish_id = Column(String(12), nullable=False)
    dish_name = Column(String(200), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Integer, nullable=False)


class OrderEvent(Base):
    __tablename__ = "order_events"

    id = Column(Integer, primary_key=True)
    order_id = Column(String(36), ForeignKey("orders.id"), nullable=False, index=True)
    status = Column(String(30), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    cart_fingerprint = Column(String(64), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, nullable=False, default=False)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    token_id = Column(String(36), primary_key=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
