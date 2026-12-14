from io import BytesIO
from unittest.mock import MagicMock, patch
from PIL import Image
import pytest
from app_factory import create_app
from extensions import db
from seed import seed_database


@pytest.fixture()
def client():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        seed_database()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _make_png_bytes() -> BytesIO:
    buf = BytesIO()
    Image.new("RGB", (64, 64), color=(34, 139, 34)).save(buf, format="PNG")
    buf.seek(0)
    return buf


def test_predict_disease_validates_file_and_extension(client):
    # Missing file -> 400
    res_missing = client.post("/api/predict-disease", data={"crop_name": "Tomato"})
    assert res_missing.status_code == 400

    # Unsupported extension -> 400
    res_ext = client.post(
        "/api/predict-disease",
        data={"crop_name": "Tomato", "image": (BytesIO(b"hello"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert res_ext.status_code == 400

    # Corrupted image -> 400
    res_bad = client.post(
        "/api/predict-disease",
        data={"crop_name": "Tomato", "image": (BytesIO(b"not-an-image"), "leaf.png")},
        content_type="multipart/form-data",
    )
    assert res_bad.status_code == 400


def test_predict_disease_returns_503_when_no_model_or_api(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = client.post(
        "/api/predict-disease",
        data={"crop_name": "Tomato", "image": (_make_png_bytes(), "leaf.png")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 503
    assert "missing" in res.get_json()["error"]["message"].lower()


def test_predict_disease_succeeds_with_live_vision(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    mock_resp = MagicMock(
        status_code=200,
        json=lambda: {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": '{"predicted_disease":"Healthy Leaf","confidence":91.5,"symptoms":"Uniform green color","recommendations":"Continue normal watering"}'
                            }
                        ]
                    }
                }
            ]
        },
    )
    with patch("integrations.disease_service.requests.post", return_value=mock_resp):
        res = client.post(
            "/api/predict-disease",
            data={"crop_name": "Tomato", "image": (_make_png_bytes(), "leaf.png")},
            content_type="multipart/form-data",
        )
    assert res.status_code == 200
    scan = res.get_json()["scan"]
    assert scan["predicted_disease"] == "Healthy Leaf"
    assert scan["confidence"] == 91.5
    assert scan["is_demo"] is False
