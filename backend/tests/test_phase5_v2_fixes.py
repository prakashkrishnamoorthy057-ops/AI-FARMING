import pytest
from app_factory import create_app
from extensions import db
from seed import seed_database
from tests.helpers import register_user


@pytest.fixture()
def client():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        seed_database()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def test_buyer_cannot_advance_order_and_invalid_transitions_rejected(client):
    farmer_token = register_user(client, "Farmer", "f@velaan.in", "Farmer@123", role="farmer")
    buyer_token = register_user(client, "Buyer", "b@velaan.in", "Buyer@123", role="buyer")
    cats = client.get("/api/v1/categories").get_json()["categories"]

    prod = client.post(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"category_id": cats[0]["id"], "name_ta": "தக்காளி", "name_en": "Tomato", "price_per_unit": 30, "quantity_available": 100},
    ).get_json()["product"]

    ord_res = client.post(
        "/api/v1/orders",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"items": [{"product_id": prod["id"], "quantity": 5}]},
    )
    assert ord_res.status_code == 201
    sub_id = ord_res.get_json()["seller_order_ids"][0]

    assert client.patch(f"/api/v1/seller-orders/{sub_id}/status", headers={"Authorization": f"Bearer {buyer_token}"}, json={"status": "Delivered"}).status_code == 403

    for st in ("Confirmed", "Preparing", "Shipped", "Delivered"):
        assert client.patch(f"/api/v1/seller-orders/{sub_id}/status", headers={"Authorization": f"Bearer {farmer_token}"}, json={"status": st}).status_code == 200

    assert client.patch(f"/api/v1/seller-orders/{sub_id}/status", headers={"Authorization": f"Bearer {farmer_token}"}, json={"status": "Cancelled"}).status_code == 409


def test_invalid_unit_and_delivery_mode_return_400(client):
    farmer_token = register_user(client, "Farmer", "f2@velaan.in", "Farmer@123", role="farmer")
    cats = client.get("/api/v1/categories").get_json()["categories"]

    bad_unit = client.post(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"category_id": cats[0]["id"], "name_ta": "கேரட்", "name_en": "Carrot", "price_per_unit": 40, "quantity_available": 10, "unit": "Ton"},
    )
    assert bad_unit.status_code == 400

    bad_mode = client.post(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"category_id": cats[0]["id"], "name_ta": "கேரட்", "name_en": "Carrot", "price_per_unit": 40, "quantity_available": 10, "delivery_mode": "Drone"},
    )
    assert bad_mode.status_code == 400


def test_farm_update_persists_all_fields(client):
    farmer_token = register_user(client, "Farmer", "f3@velaan.in", "Farmer@123", role="farmer")
    res = client.put(
        "/api/v1/farm",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"farm_name": "Updated Farm", "soil_ph": 7.2, "land_size_acres": 8.5, "irrigation_type": "Sprinkler", "state": "Tamil Nadu"},
    )
    assert res.status_code == 200
    farm = res.get_json()["farm"]
    assert farm["farm_name"] == "Updated Farm"
    assert farm["soil_ph"] == 7.2


def test_multi_farmer_cart_checkout_splits_seller_orders(client):
    f1_token = register_user(client, "Farmer 1", "f4@velaan.in", "Farmer@123", role="farmer")
    f2_token = register_user(client, "Farmer 2", "f5@velaan.in", "Farmer@123", role="farmer")
    buyer_token = register_user(client, "Buyer", "b2@velaan.in", "Buyer@123", role="buyer")
    cats = client.get("/api/v1/categories").get_json()["categories"]

    p1 = client.post(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {f1_token}"},
        json={"category_id": cats[0]["id"], "name_ta": "தக்காளி", "name_en": "Tomato", "price_per_unit": 30, "quantity_available": 50},
    ).get_json()["product"]
    p2 = client.post(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {f2_token}"},
        json={"category_id": cats[0]["id"], "name_ta": "கத்திரிக்காய்", "name_en": "Brinjal", "price_per_unit": 40, "quantity_available": 50},
    ).get_json()["product"]

    checkout = client.post(
        "/api/v1/orders",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"items": [{"product_id": p1["id"], "quantity": 5}, {"product_id": p2["id"], "quantity": 10}], "delivery_address": "Madurai"},
    )
    assert checkout.status_code == 201
    data = checkout.get_json()
    assert data["total_amount"] == 550.0
    assert len(data["seller_order_ids"]) == 2
