import asyncio
import json
import os
from pathlib import Path
from types import SimpleNamespace

import httpx
from fastapi import HTTPException
from fastapi.testclient import TestClient
from google.genai.errors import APIError

from backend.app.database import Base, SessionLocal, engine
from backend.app.main import app
from backend.app.models import Dish, Order, Restaurant, User
from backend.import_dataset import import_dataset
from backend.app.simulator import order_status_simulator
from backend.app.services.catalog import search_restaurants as search_catalog
from backend.app.agent import _explicit_approval, _gemini_http_error, _generate_gemini_response


ROOT = Path(__file__).resolve().parents[1]


def token(client, **profile):
    response = client.post("/api/eval/token", json={
        "city": "Bengaluru", "diet": "veg", "allergens": [], **profile,
    })
    assert response.status_code == 200
    return response.json()["token"]


def auth(token_value):
    return {"Authorization": f"Bearer {token_value}"}


def dataset_records():
    restaurants = json.loads((ROOT / "dataset" / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((ROOT / "dataset" / "dishes.json").read_text(encoding="utf-8"))
    return restaurants, dishes


def open_dish_matching(predicate):
    restaurants, dishes = dataset_records()
    open_restaurant_ids = {row["id"] for row in restaurants if row["is_open"]}
    return next(row for row in dishes if row["restaurant_id"] in open_restaurant_ids and predicate(row))


def closed_dish():
    restaurants, dishes = dataset_records()
    closed_ids = {row["id"] for row in restaurants if not row["is_open"]}
    return next(row for row in dishes if row["restaurant_id"] in closed_ids)


def setup_module():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        counts = import_dataset(db)
        assert counts == (120, 3000)
    finally:
        db.close()


def test_eval_token_restaurant_menu_and_search():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        missing_allergen_profile = client.post(
            "/api/eval/token", json={"city": "Bengaluru", "diet": "veg"},
        )
        assert missing_allergen_profile.status_code == 422
        bearer = token(client, diet="veg", city="Bengaluru")
        assert client.get("/api/profile", headers=auth(bearer)).json()["diet"] == "veg"
        assert client.get("/api/restaurants/R001").status_code == 200
        menu = client.get("/api/restaurants/R001/menu")
        assert menu.status_code == 200
        assert len(menu.json()["dishes"]) == 25
        results = client.get("/api/restaurants", params={"city": "Bengaluru", "diet": "veg"})
        assert results.status_code == 200
        assert results.json()["count"] > 0
        assert all(r["restaurant"]["is_open"] for r in results.json()["restaurants"])
        eta_results = client.get("/api/restaurants", params={
            "city": "Bengaluru", "diet": "veg", "max_eta": 35,
            "lat": 13.04221, "lng": 77.61355,
        }).json()["restaurants"]
        assert any(row["restaurant"]["id"] == "R001" for row in eta_results)
        assert all(
            dish["estimated_eta_minutes"] <= 35
            for row in eta_results for dish in row["matching_dishes"]
        )


def test_dish_name_search_and_profile_diet_cannot_be_broadened():
    with TestClient(app) as client:
        _, dataset_dishes = dataset_records()
        dataset_dishes_by_id = {dish["id"]: dish for dish in dataset_dishes}
        for search_term in (
            "chicken dum biryani",
            "chicken biryani",
            "Hyderabadi Chicken Biryani",
        ):
            response = client.get("/api/restaurants", params={
                "city": "Hyderabad", "diet": "nonveg", "dish_name": search_term,
            })
            assert response.status_code == 200
            result = response.json()
            assert result["count"] > 0
            dishes = [
                dish
                for row in result["restaurants"]
                for dish in row["matching_dishes"]
            ]
            assert all(
                dish["id"] in dataset_dishes_by_id
                and dish["name"] == dataset_dishes_by_id[dish["id"]]["name"]
                and dish["price"] == dataset_dishes_by_id[dish["id"]]["price"]
                and "chicken" in dish["name"].casefold()
                and "biryani" in dish["name"].casefold()
                for dish in dishes
            )

        restricted = client.get("/api/restaurants", params={
            "city": "Hyderabad",
            "diet": "veg",
            "dish_name": "chicken dum biryani",
        })
        assert restricted.status_code == 200
        assert all(
            dish["veg_type"] == "veg"
            for row in restricted.json()["restaurants"]
            for dish in row["matching_dishes"]
        )

        allergen_filtered = client.get("/api/restaurants", params={
            "city": "Hyderabad",
            "diet": "nonveg",
            "dish_name": "chicken dum biryani",
            "allergen": "peanut",
        })
        assert allergen_filtered.status_code == 200
        assert all(
            "peanut" not in {allergen.casefold() for allergen in dish["allergens"]}
            for row in allergen_filtered.json()["restaurants"]
            for dish in row["matching_dishes"]
        )

    db = SessionLocal()
    try:
        vegetarian_profile = User(
            email="catalog-veg-profile@twiggy.local",
            name="Catalog Test",
            city="Hyderabad",
            diet="veg",
            allergens=[],
        )
        results = search_catalog(
            db, city="Hyderabad", diet="nonveg", user=vegetarian_profile,
        )
        assert results["count"] > 0
        assert all(
            dish["veg_type"] == "veg"
            for row in results["restaurants"]
            for dish in row["matching_dishes"]
        )
    finally:
        db.close()


def test_gemini_errors_are_actionable_and_do_not_leak_upstream_details():
    auth_error = _gemini_http_error(APIError(400, {
        "error": {"message": "API key not valid: sentinel-secret-value"},
    }))
    assert auth_error.status_code == 502
    assert "authentication failed" in auth_error.detail
    assert "sentinel-secret-value" not in auth_error.detail

    quota_error = _gemini_http_error(APIError(429, {"error": {"message": "quota"}}))
    assert quota_error.status_code == 503
    assert "quota" in quota_error.detail.lower()

    model_error = _gemini_http_error(APIError(404, {"error": {"message": "not found"}}))
    assert model_error.status_code == 502
    assert "GEMINI_MODEL" in model_error.detail


def test_frontend_explicit_confirmation_phrase_is_accepted():
    assert _explicit_approval("Yes, place this order.")
    assert not _explicit_approval("maybe later")


def test_gemini_timeout_and_transport_errors_are_actionable():
    class FailingModels:
        def __init__(self, issue):
            self.issue = issue

        async def generate_content(self, **kwargs):
            raise self.issue

    def run_with(issue):
        client = SimpleNamespace(aio=SimpleNamespace(models=FailingModels(issue)))
        try:
            asyncio.run(_generate_gemini_response(client, "test-model", [], None))
        except HTTPException as error:
            return error
        raise AssertionError("Expected Gemini failure to raise an HTTPException.")

    timeout = run_with(httpx.ReadTimeout("sentinel-secret-value"))
    assert timeout.status_code == 504
    assert "sentinel-secret-value" not in timeout.detail

    unavailable = run_with(httpx.ConnectError("sentinel-secret-value"))
    assert unavailable.status_code == 503
    assert "sentinel-secret-value" not in unavailable.detail


def test_dataset_import_is_idempotent():
    db = SessionLocal()
    try:
        assert import_dataset(db) == (120, 3000)
        restaurant = db.get(Restaurant, "R001")
        dish = db.get(Dish, "D0001")
        original_name = restaurant.name
        original_dish_name = dish.name
        restaurant.name = "Do Not Overwrite Test Restaurant"
        dish.name = "Do Not Overwrite Test Dish"
        db.commit()

        assert import_dataset(db) == (120, 3000)
        db.refresh(restaurant)
        db.refresh(dish)
        assert restaurant.name == "Do Not Overwrite Test Restaurant"
        assert dish.name == "Do Not Overwrite Test Dish"

        restaurant.name = original_name
        dish.name = original_dish_name
        db.commit()
    finally:
        db.close()


def test_signup_login_profile_update_and_logout():
    with TestClient(app) as client:
        signup = client.post("/api/signup", json={
            "email": "phase2@gmail.com", "password": "a-strong-password",
            "name": "Phase Two", "city": "Pune", "diet": "jain", "allergens": [], "budget": 800,
        })
        assert signup.status_code == 201, signup.text
        assert signup.json()["profile"]["budget"] == 800
        token_value = signup.json()["token"]
        login = client.post("/api/login", json={
            "email": "phase2@gmail.com", "password": "a-strong-password",
        })
        assert login.status_code == 200
        bearer = login.json()["token"]
        profile = client.get("/api/profile", headers=auth(bearer)).json()
        assert profile["city"] == "Pune"
        assert profile["budget"] == 800
        changed = client.put("/api/profile", json={
            "city": "Bengaluru", "lat": 13.04221, "lng": 77.61355, "budget": 1250,
        }, headers=auth(bearer))
        assert changed.status_code == 200
        assert changed.json()["lat"] == 13.04221
        assert changed.json()["budget"] == 1250
        assert client.post("/api/logout", headers=auth(bearer)).status_code == 200
        assert client.get("/api/profile", headers=auth(bearer)).status_code == 401
        assert client.get("/api/profile", headers=auth(token_value)).status_code == 200


def test_chat_without_gemini_key_reports_setup_instead_of_fake_ai(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with TestClient(app) as client:
        bearer = token(client, diet="veg")
        response = client.post("/api/chat", json={"message": "Find me dinner"},
                               headers=auth(bearer))
        assert response.status_code == 200
        assert response.json()["mode"] == "mock"
        assert "not configured" in response.json()["message"]
        assert response.json()["tool_calls"] == []


def test_chat_requires_a_valid_rupee_budget_before_calling_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "local-test-placeholder")

    def unexpected_gemini_call(*args, **kwargs):
        raise AssertionError("Gemini must not be called before the budget is valid.")

    monkeypatch.setattr("backend.app.agent.genai.Client", unexpected_gemini_call)
    with TestClient(app) as client:
        missing_budget = token(client, city="Hyderabad", diet="nonveg")
        missing_response = client.post(
            "/api/chat",
            json={"message": "Find chicken biryani"},
            headers=auth(missing_budget),
        )
        assert missing_response.status_code == 200
        assert missing_response.json()["mode"] == "clarification"
        assert "set your default food budget" in missing_response.json()["message"].lower()
        assert missing_response.json()["tool_calls"] == []

        invalid_budget = token(client, city="Hyderabad", diet="nonveg", budget=1)
        invalid_response = client.post(
            "/api/chat",
            json={"message": "Find chicken biryani"},
            headers=auth(invalid_budget),
        )
        assert invalid_response.status_code == 200
        assert invalid_response.json()["mode"] == "clarification"
        assert "₹1" in invalid_response.json()["message"]
        assert "₹92" in invalid_response.json()["message"]
        assert invalid_response.json()["tool_calls"] == []


def test_diet_allergen_and_closed_restaurant_guards():
    with TestClient(app) as client:
        vegan_user = token(client, diet="veg")
        nonveg_dish = open_dish_matching(lambda row: row["veg_type"] == "nonveg")
        result = client.post("/api/cart/add", json={"dish_id": nonveg_dish["id"]},
                             headers=auth(vegan_user))
        assert result.status_code == 422

        peanut_dish = open_dish_matching(lambda row: "peanut" in row["allergens"])
        peanut_user = token(client, diet="nonveg", allergens=["peanuts"])
        result = client.post("/api/cart/add", json={"dish_id": peanut_dish["id"]},
                             headers=auth(peanut_user))
        assert result.status_code == 422

        closed = closed_dish()
        result = client.post("/api/cart/add", json={"dish_id": closed["id"]},
                             headers=auth(token(client)))
        assert result.status_code == 409


def test_order_details_cancellation_and_large_order_confirmation():
    with TestClient(app) as client:
        bearer = token(client, diet="veg")
        added = client.post("/api/cart/add", json={"dish_id": "D0001", "quantity": 10},
                            headers=auth(bearer))
        assert added.status_code == 200
        preview = client.post("/api/orders/preview", headers=auth(bearer)).json()
        assert preview["subtotal"] == preview["total"]
        assert preview["taxes"] is None
        assert preview["delivery_fee"] is None
        assert "not configured or included" in preview["pricing_note"]
        assert preview["total"] > 2000
        assert preview["requires_high_value_confirmation"] is True
        rejected = client.post("/api/orders/place", json={"confirmation_id": preview["confirmation_id"]},
                               headers=auth(bearer))
        assert rejected.status_code == 409
        created = client.post("/api/orders/place", json={
            "confirmation_id": preview["confirmation_id"], "high_value_confirmed": True,
        }, headers=auth(bearer))
        assert created.status_code == 200
        order_id = created.json()["id"]
        assert client.get("/api/orders", headers=auth(bearer)).json()[0]["id"] == order_id
        assert client.get(f"/api/orders/{order_id}", headers=auth(bearer)).status_code == 200
        cancelled = client.post(f"/api/orders/{order_id}/cancel", headers=auth(bearer))
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "CANCELLED"
        assert client.post(f"/api/orders/{order_id}/cancel", headers=auth(bearer)).status_code == 409


def test_confirmation_is_single_use_and_user_scoped():
    with TestClient(app) as client:
        owner = token(client, diet="veg", budget=1000)
        other = token(client, diet="veg", budget=1000)
        added = client.post("/api/cart/add", json={"dish_id": "D0001"},
                            headers=auth(owner))
        assert added.status_code == 200
        preview = client.post("/api/orders/preview", headers=auth(owner)).json()
        wrong_user = client.post("/api/orders/place", json={"confirmation_id": preview["confirmation_id"]},
                                 headers=auth(other))
        assert wrong_user.status_code == 403
        placed = client.post("/api/orders/place", json={"confirmation_id": preview["confirmation_id"]},
                             headers=auth(owner))
        assert placed.status_code == 200
        repeated = client.post("/api/orders/place", json={"confirmation_id": preview["confirmation_id"]},
                               headers=auth(owner))
        assert repeated.status_code == 409
        assert client.get(f"/api/orders/{placed.json()['id']}", headers=auth(other)).status_code == 404


def test_cart_change_invalidates_confirmation():
    with TestClient(app) as client:
        bearer = token(client, diet="veg", budget=1000)
        client.post("/api/cart/add", json={"dish_id": "D0001"}, headers=auth(bearer))
        preview = client.post("/api/orders/preview", headers=auth(bearer)).json()
        item_id = client.get("/api/cart", headers=auth(bearer)).json()["items"][0]["item_id"]
        updated = client.put(f"/api/cart/items/{item_id}", json={"quantity": 2}, headers=auth(bearer))
        assert updated.status_code == 200
        placed = client.post("/api/orders/place", json={"confirmation_id": preview["confirmation_id"]},
                             headers=auth(bearer))
        assert placed.status_code == 409
        assert client.delete(f"/api/cart/items/{item_id}", headers=auth(bearer)).status_code == 200
        assert client.get("/api/cart", headers=auth(bearer)).json()["items"] == []


def test_order_simulator_advances_without_reversing():
    with TestClient(app) as client:
        bearer = token(client, diet="veg", budget=1000)
        client.post("/api/cart/add", json={"dish_id": "D0001"}, headers=auth(bearer))
        preview = client.post("/api/orders/preview", headers=auth(bearer)).json()
        created = client.post("/api/orders/place", json={"confirmation_id": preview["confirmation_id"]},
                              headers=auth(bearer)).json()

        async def advance_one_step():
            os.environ["ORDER_STATUS_INTERVAL_SECONDS"] = "1"
            task = asyncio.create_task(order_status_simulator())
            try:
                await asyncio.sleep(1.2)
            finally:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        asyncio.run(advance_one_step())
        db = SessionLocal()
        try:
            order = db.get(Order, created["id"])
            assert order.status == "ACCEPTED"
            assert [event.status for event in order.events] == ["PLACED", "ACCEPTED"]
        finally:
            db.close()
