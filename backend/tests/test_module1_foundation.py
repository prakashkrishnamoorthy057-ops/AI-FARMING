import pytest
from app_factory import create_app
from errors.exceptions import ConflictError
from extensions import db


@pytest.fixture()
def foundation_app():
    app = create_app("testing")

    @app.route("/api/v1/_test-error")
    def trigger_app_error():
        raise ConflictError("Simulated conflict error", details={"field": "sku"})

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def test_app_factory_and_config(foundation_app):
    assert foundation_app.config["TESTING"] is True
    assert foundation_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] is False
    assert "pool_pre_ping" in foundation_app.config["SQLALCHEMY_ENGINE_OPTIONS"]


def test_health_and_ready_endpoints(foundation_app):
    client = foundation_app.test_client()
    health = client.get("/api/v1/health", headers={"X-Request-Id": "req_test_123"})
    assert health.status_code == 200
    assert health.headers["X-Request-Id"] == "req_test_123"
    assert health.get_json()["status"] == "ok"

    ready = client.get("/api/v1/ready")
    assert ready.status_code == 200
    assert ready.get_json()["ready"] is True


def test_centralized_error_handling_and_request_id(foundation_app):
    client = foundation_app.test_client()
    res = client.get("/api/v1/_test-error", headers={"X-Request-Id": "req_err_999"})
    assert res.status_code == 409
    body = res.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "CONFLICT"
    assert body["error"]["message"] == "Simulated conflict error"
    assert body["error"]["details"] == {"field": "sku"}
    assert body["error"]["request_id"] == "req_err_999"

    not_found = client.get("/api/v1/nonexistent-route")
    assert not_found.status_code == 404
    assert not_found.get_json()["success"] is False
    assert not_found.get_json()["error"]["code"] == "NOT_FOUND"
