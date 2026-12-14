import base64
import json
import os
from io import BytesIO
import numpy as np
import requests
from PIL import Image
from errors.exceptions import ExternalServiceError, ValidationError

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.environ.get(
    "DISEASE_MODEL_PATH",
    os.path.join(BASE_DIR, "models_ml", "crop_disease_model.h5"),
)
CLASS_MAP_PATH = os.environ.get(
    "DISEASE_CLASS_MAP_PATH",
    os.path.join(BASE_DIR, "models_ml", "class_names.json"),
)

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB

_KERAS_MODEL = None
_CLASS_NAMES = None


def _load_keras_model():
    global _KERAS_MODEL, _CLASS_NAMES
    if not os.path.exists(MODEL_PATH):
        return None, None
    try:
        import tensorflow as tf  # type: ignore

        if _KERAS_MODEL is None:
            _KERAS_MODEL = tf.keras.models.load_model(MODEL_PATH)
        if _CLASS_NAMES is None and os.path.exists(CLASS_MAP_PATH):
            with open(CLASS_MAP_PATH, "r", encoding="utf-8") as f:
                _CLASS_NAMES = json.load(f)
        return _KERAS_MODEL, _CLASS_NAMES
    except ImportError:
        return None, None


def validate_and_preprocess_image(file_storage) -> tuple[bytes, str, np.ndarray]:
    if not file_storage or not file_storage.filename:
        raise ValidationError("No leaf image file uploaded.")

    filename = file_storage.filename.lower()
    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(f"Unsupported image format '.{ext}'. Allowed: jpg, jpeg, png, webp.")

    raw_bytes = file_storage.read()
    if not raw_bytes:
        raise ValidationError("Uploaded image file is empty.")
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise ValidationError("Image file exceeds maximum allowed size of 10 MB.")

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(BytesIO(raw_bytes)) as img:
            rgb = img.convert("RGB").resize((224, 224))
            arr = np.asarray(rgb, dtype=np.float32) / 255.0
            arr = np.expand_dims(arr, axis=0)
    except Exception:
        raise ValidationError("Invalid or corrupted image file.")

    mime = f"image/{'jpeg' if ext in ('jpg', 'jpeg') else ext}"
    return raw_bytes, mime, arr


def predict_disease_from_upload(file_storage, crop_name: str) -> dict:
    raw_bytes, mime_type, preprocessed_arr = validate_and_preprocess_image(file_storage)

    # 1. Try local trained TensorFlow/Keras CNN model if present
    model, class_names = _load_keras_model()
    if model is not None and class_names:
        preds = model.predict(preprocessed_arr)
        idx = int(np.argmax(preds[0]))
        score = round(float(preds[0][idx]) * 100.0, 2)
        label = class_names[idx] if idx < len(class_names) else f"Class_{idx}"
        return {
            "crop_name": crop_name,
            "predicted_disease": label,
            "confidence": score,
            "confidence_note": "Uncalibrated CNN softmax score",
            "symptoms": f"Detected visual leaf pattern matching {label} by trained CNN.",
            "recommendations": "Isolate affected foliage and consult your local agricultural extension officer for targeted treatment.",
            "model_backend": "tensorflow-keras-cnn",
        }

    # 2. Try live Gemini Vision API if configured in backend/.env
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    if gemini_key:
        b64 = base64.b64encode(raw_bytes).decode("ascii")
        prompt = (
            f"You are an expert agricultural plant pathologist. Inspect this uploaded leaf image (user selected crop: {crop_name}). "
            "If the image is NOT a plant leaf, set predicted_disease to 'Not a plant leaf' and confidence to 0. "
            "Return ONLY valid JSON with keys: predicted_disease (string), confidence (number 0-100), "
            "symptoms (string), recommendations (string)."
        )
        try:
            resp = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={gemini_key}",
                json={
                    "contents": [
                        {
                            "parts": [
                                {"text": prompt},
                                {"inline_data": {"mime_type": mime_type, "data": b64}},
                            ]
                        }
                    ]
                },
                timeout=15,
            )
            if resp.status_code == 200:
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                parsed = json.loads(cleaned)
                return {
                    "crop_name": crop_name,
                    "predicted_disease": parsed.get("predicted_disease", "Unknown"),
                    "confidence": float(parsed.get("confidence", 0)),
                    "confidence_note": "Uncalibrated model score (Gemini Vision)",
                    "symptoms": parsed.get("symptoms", ""),
                    "recommendations": parsed.get("recommendations", ""),
                    "model_backend": "gemini-3.5-flash-lite-vision",
                }
            raise ExternalServiceError(f"Vision inference API error ({resp.status_code}).")
        except ExternalServiceError:
            raise
        except Exception as exc:
            raise ExternalServiceError(f"Failed to run vision inference: {exc}")

    # 3. No trained model file and no live API configured -> explicit error, never demo mode
    raise ExternalServiceError(
        f"Trained CNN model file is missing at '{MODEL_PATH}' and no live vision API key is configured.",
        status_code=503,
    )
