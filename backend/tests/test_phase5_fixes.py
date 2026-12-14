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


def test_malformed_uuid_returns_400_not_500(client):
    token = register_user(client, "Farmer", "f1@velaan.in", "Farmer@123", role="farmer")
    headers = {"Authorization": f"Bearer {token}"}

    res_prod = client.patch("/api/v1/products/not-a-valid-uuid", headers=headers, json={"price_per_unit": 50})
    assert res_prod.status_code == 400
    assert res_prod.get_json()["error"]["code"] == "VALIDATION_ERROR"

    res_ord = client.patch("/api/v1/seller-orders/bad-uuid/status", headers=headers, json={"status": "Confirmed"})
    assert res_ord.status_code == 400
    assert res_ord.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_anonymous_dashboard_does_not_leak_user_data(client):
    res = client.get("/api/v1/dashboard/overview")
    assert res.status_code == 200
    body = res.get_json()
    assert body["is_authenticated"] is False
    assert body["notifications"] == []
    assert body["recent_scans"] == []
    assert body["farm"] is None
    assert body["weather_trend"] == []
    assert body["crop_health_trend"] == []


def test_production_config_rejects_default_secrets(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="Production requires a non-default"):
        create_app("production")
