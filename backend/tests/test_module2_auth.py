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


def test_register_login_refresh_and_logout(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Kavitha S",
            "email": "kavitha@velaan.in",
            "password": "Password@123",
            "role": "farmer",
            "preferred_lang": "ta",
            "farm_name": "Kavitha Farm",
            "location": "Erode",
        },
    )
    assert reg.status_code == 201
    reg_data = reg.get_json()
    assert reg_data["user"]["role"] == "farmer"

    dup = client.post(
        "/api/v1/auth/register",
        json={"name": "Kavitha", "email": "kavitha@velaan.in", "password": "Password@123", "role": "buyer"},
    )
    assert dup.status_code == 409

    bad_login = client.post("/api/v1/auth/login", json={"email": "kavitha@velaan.in", "password": "wrong"})
    assert bad_login.status_code == 401

    ref = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {reg_data['refresh_token']}"},
    )
    assert ref.status_code == 200
    new_access = ref.get_json()["access_token"]

    out = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {new_access}"})
    assert out.status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"}).status_code == 401


def test_password_reset_flow(client):
    register_user(client, "Buyer One", "buyer@velaan.in", "Buyer@123", role="buyer")
    req = client.post("/api/v1/auth/password-reset/request", json={"email": "buyer@velaan.in"})
    assert req.status_code == 200
    reset_token = req.get_json()["dev_reset_token"]

    confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "NewBuyer@123"},
    )
    assert confirm.status_code == 200

    reuse = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "Another@123"},
    )
    assert reuse.status_code == 400
    assert client.post("/api/v1/auth/login", json={"email": "buyer@velaan.in", "password": "NewBuyer@123"}).status_code == 200


def test_email_verification_and_rbac(client):
    token = register_user(client, "Buyer Two", "buyer2@velaan.in", "Buyer@123", role="buyer")
    headers = {"Authorization": f"Bearer {token}"}

    req = client.post("/api/v1/auth/verify/request", headers=headers, json={"channel": "email"})
    assert req.status_code == 200
    otp = req.get_json()["dev_otp"]

    assert client.post("/api/v1/auth/verify/confirm", headers=headers, json={"channel": "email", "otp": "000000"}).status_code == 400
    ok = client.post("/api/v1/auth/verify/confirm", headers=headers, json={"channel": "email", "otp": otp})
    assert ok.status_code == 200
    assert ok.get_json()["verified"] is True

    cats = client.get("/api/v1/categories").get_json()["categories"]
    rbac = client.post(
        "/api/v1/products",
        headers=headers,
        json={"category_id": cats[0]["id"], "name_ta": "தக்காளி", "name_en": "Tomato", "price_per_unit": 20, "quantity_available": 10},
    )
    assert rbac.status_code == 403
