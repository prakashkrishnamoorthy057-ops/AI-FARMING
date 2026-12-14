import hashlib
import hmac
import json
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


def test_health_and_categories(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"
    cats = client.get("/api/v1/categories").get_json()["categories"]
    assert len(cats) == 11


def test_bilingual_search_same_product(client):
    farmer_token = register_user(client, "Murugan", "murugan@velaan.in", "Farmer@123", role="farmer")
    cats = client.get("/api/v1/categories").get_json()["categories"]
    client.post(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"category_id": cats[0]["id"], "name_ta": "தக்காளி", "name_en": "Tomato", "price_per_unit": 30, "quantity_available": 500},
    )
    ta = client.get("/api/v1/products?q=தக்காளி").get_json()["products"]
    en = client.get("/api/v1/products?q=Tomato").get_json()["products"]
    assert len(ta) == 1
    assert ta[0]["id"] == en[0]["id"]


def test_order_reservation_cancellation_and_payment_webhook(client):
    farmer_token = register_user(client, "Murugan", "murugan2@velaan.in", "Farmer@123", role="farmer")
    buyer_token = register_user(client, "Arun", "arun@velaan.in", "Buyer@123", role="buyer")
    cats = client.get("/api/v1/categories").get_json()["categories"]

    prod = client.post(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"category_id": cats[0]["id"], "name_ta": "தக்காளி", "name_en": "Tomato", "price_per_unit": 30, "quantity_available": 500, "min_order": 5},
    ).get_json()["product"]
    lid = prod["id"]

    over = client.post(
        "/api/v1/orders",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"items": [{"product_id": lid, "quantity": 9999}]},
    )
    assert over.status_code == 409

    order_res = client.post(
        "/api/v1/orders",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"items": [{"product_id": lid, "quantity": 10}], "delivery_address": "Coimbatore"},
    )
    assert order_res.status_code == 201
    order_data = order_res.get_json()
    assert order_data["total_amount"] == 300.0

    tomato_after = client.get("/api/v1/products?q=Tomato").get_json()["products"][0]
    assert tomato_after["quantity_available"] == 490.0

    intent1 = client.post(
        "/api/v1/payments/intent",
        headers={"Authorization": f"Bearer {buyer_token}", "Idempotency-Key": "idem-123"},
        json={"order_id": order_data["order_id"], "method": "upi"},
    )
    assert intent1.status_code == 201

    wh_payload = json.dumps(
        {
            "event_id": "evt_001",
            "event_type": "payment.captured",
            "gateway_order_id": intent1.get_json()["gateway_order_id"],
            "gateway_txn_id": "txn_001",
        }
    ).encode()
    sig = hmac.new(b"dev-webhook-secret", wh_payload, hashlib.sha256).hexdigest()
    wh_res = client.post(
        "/api/v1/payments/webhooks/razorpay",
        data=wh_payload,
        content_type="application/json",
        headers={"X-Webhook-Signature": sig},
    )
    assert wh_res.status_code == 200

    sub_id = order_data["seller_order_ids"][0]
    cancel = client.patch(
        f"/api/v1/seller-orders/{sub_id}/status",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"status": "Cancelled"},
    )
    assert cancel.status_code == 200
    tomato_restored = client.get("/api/v1/products?q=Tomato").get_json()["products"][0]
    assert tomato_restored["quantity_available"] == 500.0


def test_user_entered_market_prices_and_unconfigured_ai(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("PLANT_ID_API_KEY", raising=False)
    monkeypatch.delenv("PLANT_DISEASE_API_URL", raising=False)

    assert client.get("/api/v1/dashboard/overview").status_code == 200
    assert client.get("/api/v1/irrigation").status_code == 200
    assert client.post("/api/v1/crop-recommendation", json={"soil_type": "Red Loam"}).status_code == 200

    # Unconfigured AI returns explicit 502 (no fake responses)
    assert client.post("/api/v1/disease-detection", json={"crop_name": "Tomato", "image_name": "leaf.jpg"}).status_code == 502
    assert client.post("/api/v1/chat", json={"message": "hello", "language": "en"}).status_code == 502

    # User-entered market price
    token = register_user(client, "Farmer MP", "mp@velaan.in", "Farmer@123", role="farmer")
    save_mp = client.post(
        "/api/v1/market-prices",
        headers={"Authorization": f"Bearer {token}"},
        json={"crop_en": "Tomato", "crop_ta": "தக்காளி", "market": "Pollachi", "district": "Coimbatore", "min_price": 2000, "max_price": 3000, "modal_price": 2500},
    )
    assert save_mp.status_code == 201
    prices = client.get("/api/v1/market-prices?crop=Tomato").get_json()["prices"]
    assert len(prices) == 1
    assert prices[0]["modal_price"] == 2500.0
