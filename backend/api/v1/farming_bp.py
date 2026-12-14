import os
from decimal import Decimal
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from extensions import db
from integrations.disease_service import MODEL_PATH, predict_disease_from_upload
from integrations.providers import (
    AgmarknetMarketProvider,
    LLMProvider,
    PlantDiseaseProvider,
    WeatherProvider,
)
from models import (
    AiPredictionRecord,
    ChatMessage,
    ChatSession,
    Crop,
    DiseaseDetectionRecord,
    Farm,
    FarmLocation,
    Farmer,
    MarketLocation,
    MarketPrice,
    Notification,
    PriceSource,
    ProductListing,
    SellerOrder,
    SoilProfile,
    User,
)
from security.decorators import require_auth

farming_bp = Blueprint("farming_v1", __name__)


def _optional_user() -> User | None:
    try:
        verify_jwt_in_request(optional=True)
        ident = get_jwt_identity()
        if ident:
            import uuid
            return db.session.get(User, uuid.UUID(str(ident)))
    except Exception:
        pass
    return None


@farming_bp.route("/health", methods=["GET"])
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "AI Farming Assistant + Velaan Market API v1",
            "gemini_configured": bool(os.environ.get("GEMINI_API_KEY")),
            "sensor_connected": bool(os.environ.get("IOT_SENSOR_ENDPOINT")),
        }
    )


@farming_bp.route("/ready", methods=["GET"])
def ready():
    db.session.execute(db.text("SELECT 1"))
    return jsonify({"ready": True})


@farming_bp.route("/dashboard/overview", methods=["GET"])
def overview():
    user = _optional_user()
    farmer = Farmer.query.filter_by(user_id=user.id).first() if user else None
    farm = Farm.query.filter_by(farmer_id=farmer.id).first() if farmer else None
    loc = farm.location if farm else None
    soil = farm.soil_profiles[0] if farm and farm.soil_profiles else None

    notifications = (
        Notification.query.filter_by(user_id=user.id).order_by(Notification.created_at.desc()).limit(5).all()
        if user
        else []
    )
    scans = (
        DiseaseDetectionRecord.query.filter_by(user_id=user.id)
        .order_by(DiseaseDetectionRecord.created_at.desc())
        .limit(5)
        .all()
        if user
        else []
    )

    total_products = (
        ProductListing.query.filter_by(farmer_id=farmer.id, is_active=True).count() if farmer else 0
    )
    orders_q = (
        SellerOrder.query.filter(SellerOrder.farmer_id == farmer.id, SellerOrder.status != "Cancelled").all()
        if farmer
        else []
    )

    # Compute real market comparison from actual farmer product listings in DB
    market_comparison = []
    if farmer:
        listings = ProductListing.query.filter_by(farmer_id=farmer.id, is_active=True).limit(6).all()
        for lst in listings:
            trans = {t.lang_code: t.name for t in lst.product.translations}
            label = f"{trans.get('en', '')} / {trans.get('ta', '')}".strip(" /")
            market_comparison.append(
                {
                    "crop": label,
                    "velaan_price": float(lst.price_per_unit),
                }
            )

    return jsonify(
        {
            "is_authenticated": bool(user),
            "farm": {
                "farm_name": farm.farm_name,
                "location": loc.village_or_town if loc else "",
                "district": loc.district if loc else "",
                "soil_type": soil.soil_type if soil else "Red Loam",
                "soil_ph": float(soil.soil_ph) if soil and soil.soil_ph else 6.8,
                "land_size_acres": float(farm.land_size_acres),
            }
            if farm
            else None,
            "notifications": [
                {
                    "id": str(n.id),
                    "title_ta": n.title_ta,
                    "title_en": n.title_en,
                    "message_ta": n.message_ta,
                    "message_en": n.message_en,
                    "type": n.type,
                }
                for n in notifications
            ],
            "recent_scans": [
                {
                    "id": str(s.id),
                    "crop_name": s.image_storage_key,
                    "predicted_disease": s.predictions[0].predicted_label if s.predictions else "N/A",
                    "confidence": float(s.predictions[0].confidence_score) if s.predictions else 0,
                }
                for s in scans
            ],
            "stats": {
                "total_products": total_products,
                "total_orders": len(orders_q),
                "total_revenue": float(sum(o.subtotal_amount for o in orders_q)),
            },
            "weather_trend": [],
            "crop_health_trend": [],
            "market_comparison": market_comparison,
        }
    )


@farming_bp.route("/farm", methods=["GET", "PUT"])
@require_auth
def farm_profile():
    from flask import g
    from errors.exceptions import ValidationError

    farmer = Farmer.query.filter_by(user_id=g.current_user.id).first()
    if not farmer:
        return jsonify({"farm": None})
    farm = Farm.query.filter_by(farmer_id=farmer.id).first()
    if request.method == "PUT" and farm:
        data = request.get_json(silent=True) or {}
        if data.get("farm_name"):
            farm.farm_name = data["farm_name"]
        if data.get("irrigation_type"):
            farm.irrigation_type = data["irrigation_type"]
        if "land_size_acres" in data and data["land_size_acres"] is not None:
            size = Decimal(str(data["land_size_acres"]))
            if size <= 0:
                raise ValidationError("land_size_acres must be positive.")
            farm.land_size_acres = size
        if farm.location:
            if data.get("location"):
                farm.location.village_or_town = data["location"]
            if data.get("district"):
                farm.location.district = data["district"]
            if data.get("state"):
                farm.location.state = data["state"]
        if farm.soil_profiles:
            if data.get("soil_type"):
                farm.soil_profiles[0].soil_type = data["soil_type"]
            if "soil_ph" in data and data["soil_ph"] is not None:
                ph = Decimal(str(data["soil_ph"]))
                if ph < 0 or ph > 14:
                    raise ValidationError("soil_ph must be between 0 and 14.")
                farm.soil_profiles[0].soil_ph = ph
        db.session.commit()
    loc = farm.location if farm else None
    soil = farm.soil_profiles[0] if farm and farm.soil_profiles else None
    return jsonify(
        {
            "farm": {
                "id": str(farm.id),
                "farm_name": farm.farm_name,
                "location": loc.village_or_town if loc else "",
                "district": loc.district if loc else "",
                "state": loc.state if loc else "Tamil Nadu",
                "soil_type": soil.soil_type if soil else "Red Loam",
                "soil_ph": float(soil.soil_ph) if soil and soil.soil_ph else 6.8,
                "land_size_acres": float(farm.land_size_acres),
                "irrigation_type": farm.irrigation_type,
            }
            if farm
            else None
        }
    )


@farming_bp.route("/weather", methods=["GET"])
def weather():
    district = request.args.get("district", "Coimbatore")
    return jsonify(WeatherProvider.get_forecast(district))


@farming_bp.route("/disease-detection", methods=["GET", "POST"])
def disease_detection():
    user = _optional_user()
    if request.method == "GET":
        scans = (
            DiseaseDetectionRecord.query.filter_by(user_id=user.id)
            .order_by(DiseaseDetectionRecord.created_at.desc())
            .limit(10)
            .all()
            if user
            else []
        )
        return jsonify(
            {
                "scans": [
                    {
                        "id": str(s.id),
                        "crop_name": s.image_storage_key,
                        "image_name": s.image_storage_key,
                        "predicted_disease": s.predictions[0].predicted_label if s.predictions else "",
                        "confidence": float(s.predictions[0].confidence_score) if s.predictions else 0,
                        "is_demo": s.predictions[0].is_demo if s.predictions else False,
                        "symptoms": s.predictions[0].symptoms_summary if s.predictions else "",
                        "recommendations": s.predictions[0].recommended_actions if s.predictions else "",
                        "created_at": s.created_at.isoformat(),
                    }
                    for s in scans
                ],
                "model_connected": bool(os.environ.get("GEMINI_API_KEY") or os.path.exists(MODEL_PATH)),
            }
        )

    data = request.get_json(silent=True) or {}
    crop_name = (data.get("crop_name") or "Tomato").strip()
    image_name = (data.get("image_name") or "leaf.jpg").strip()
    image_base64 = data.get("image_base64") or ""
    mime_type = data.get("mime_type") or "image/jpeg"
    analysis = PlantDiseaseProvider().analyze_leaf(crop_name, image_name, image_base64=image_base64, mime_type=mime_type)

    if user:
        scan = DiseaseDetectionRecord(user_id=user.id, image_storage_key=image_name)
        db.session.add(scan)
        db.session.flush()
        pred = AiPredictionRecord(
            scan_id=scan.id,
            model_name=analysis["model_name"],
            model_version=analysis["model_version"],
            is_demo=analysis["is_demo"],
            predicted_label=analysis["predicted_label"],
            confidence_score=Decimal(str(analysis["confidence_score"])),
            symptoms_summary=analysis["symptoms_summary"],
            recommended_actions=analysis["recommended_actions"],
        )
        db.session.add(pred)
        db.session.commit()
        scan_id = str(scan.id)
        created_at = scan.created_at.isoformat()
    else:
        import uuid
        from datetime import datetime, timezone
        scan_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()

    return jsonify(
        {
            "scan": {
                "id": scan_id,
                "crop_name": crop_name,
                "image_name": image_name,
                "predicted_disease": analysis["predicted_label"],
                "confidence": analysis["confidence_score"],
                "is_demo": analysis["is_demo"],
                "symptoms": analysis["symptoms_summary"],
                "recommendations": analysis["recommended_actions"],
                "created_at": created_at,
            },
            "is_demo": analysis["is_demo"],
            "configured": analysis["configured"],
            "notice": analysis["notice"],
        }
    )


@farming_bp.route("/predict-disease", methods=["POST"])
def predict_disease():
    user = _optional_user()
    file_storage = request.files.get("image")
    crop_name = (request.form.get("crop_name") or "Unknown Crop").strip()

    result = predict_disease_from_upload(file_storage, crop_name)
    image_name = file_storage.filename if file_storage and file_storage.filename else "leaf.jpg"

    if user:
        scan = DiseaseDetectionRecord(user_id=user.id, image_storage_key=image_name)
        db.session.add(scan)
        db.session.flush()
        pred = AiPredictionRecord(
            scan_id=scan.id,
            model_name=result["model_backend"],
            model_version="live",
            is_demo=False,
            predicted_label=result["predicted_disease"],
            confidence_score=Decimal(str(min(max(result["confidence"], 0), 100))),
            symptoms_summary=result["symptoms"],
            recommended_actions=result["recommendations"],
        )
        db.session.add(pred)
        db.session.commit()
        scan_id = str(scan.id)
        created_at = scan.created_at.isoformat()
    else:
        import uuid
        from datetime import datetime, timezone
        scan_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()

    return jsonify(
        {
            "scan": {
                "id": scan_id,
                "crop_name": result["crop_name"],
                "image_name": image_name,
                "predicted_disease": result["predicted_disease"],
                "confidence": result["confidence"],
                "confidence_note": result["confidence_note"],
                "symptoms": result["symptoms"],
                "recommendations": result["recommendations"],
                "model_backend": result["model_backend"],
                "is_demo": False,
                "created_at": created_at,
            }
        }
    ), 200


@farming_bp.route("/crop-recommendation", methods=["POST"])
def crop_recommendation():
    data = request.get_json(silent=True) or {}
    soil_type = (data.get("soil_type") or "Red Loam").lower()
    soil_ph = float(data.get("soil_ph") or 6.8)
    water = (data.get("water_availability") or "Moderate").lower()
    rainfall = float(data.get("rainfall_mm") or 800)

    recs = []
    if "alluvial" in soil_type or "clay" in soil_type or water == "high" or rainfall >= 1000:
        recs.append(
            {
                "crop_ta": "பொன்னி / சீரக சம்பா நெல்",
                "crop_en": "Ponni / Seeraga Samba Paddy",
                "reason_ta": "வண்டல் மற்றும் களிமண் நிலமும் அதிக நீர் வசதியும் நெல் சாகுபடிக்கு ஏற்றது.",
                "reason_en": "Clay/alluvial soil and abundant water favor paddy cultivation.",
                "season": "Samba / Kuruvai",
                "water_req": "High (1200–1400 mm)",
                "duration": "120–135 days",
                "guidance": "Maintain 2–5 cm standing water during vegetative stage.",
            }
        )
    if 6.0 <= soil_ph <= 7.5 and ("loam" in soil_type or "red" in soil_type):
        recs.append(
            {
                "crop_ta": "தக்காளி / கத்திரிக்காய்",
                "crop_en": "Tomato / Brinjal",
                "reason_ta": "செம்மண் மற்றும் நடுநிலை pH (6.0–7.5) காய்கறி பயிர்களுக்கு உயர் மகசூல் தரும்.",
                "reason_en": "Well-drained red loam with neutral pH gives high vegetable yields.",
                "season": "All Seasons (Irrigated)",
                "water_req": "Moderate (Drip recommended)",
                "duration": "90–110 days",
                "guidance": "Use raised beds with drip irrigation and mulching.",
            }
        )
    if not recs:
        recs.append(
            {
                "crop_ta": "கேழ்வரகு / கம்பு",
                "crop_en": "Ragi / Pearl Millet",
                "reason_ta": "வறட்சியைத் தாங்கி வளரும் சிறுதானியப் பயிர்கள்.",
                "reason_en": "Drought-resilient millets thrive in light soils.",
                "season": "Kharif / Rainfed",
                "water_req": "Low (350–500 mm)",
                "duration": "95–110 days",
                "guidance": "Apply farmyard manure before sowing.",
            }
        )
    return jsonify({"recommendations": recs, "is_demo_rule_engine": True})


@farming_bp.route("/irrigation", methods=["GET"])
def irrigation():
    user = _optional_user()
    farmer = Farmer.query.filter_by(user_id=user.id).first() if user else None
    farm = Farm.query.filter_by(farmer_id=farmer.id).first() if farmer else None
    sensor_connected = bool(os.environ.get("IOT_SENSOR_ENDPOINT"))
    return jsonify(
        {
            "sensor_connected": sensor_connected,
            "soil_moisture_percent": None,
            "soil_moisture_note": (
                "Live sensor connected"
                if sensor_connected
                else "No physical IoT soil moisture sensor connected. Connect an ESP32/LoRaWAN sensor endpoint to enable live readings."
            ),
            "crop_type": farm.irrigation_type if farm else "No farm profile configured",
            "last_irrigation": None,
            "suggested_status_ta": "நேரடி வானிலை மற்றும் பண்ணை விவரங்களைச் சரிபார்க்கவும்",
            "suggested_status_en": "Configure farm profile & weather/sensor integration for irrigation guidance",
            "weekly_water_liters": [],
        }
    )


@farming_bp.route("/market-prices", methods=["GET", "POST"])
def market_prices():
    if request.method == "POST":
        from flask import g
        from datetime import date
        from errors.exceptions import ValidationError

        verify_jwt_in_request()
        data = request.get_json(silent=True) or {}
        crop_en = (data.get("crop_en") or "").strip()
        crop_ta = (data.get("crop_ta") or crop_en).strip()
        market_name = (data.get("market") or "").strip()
        district = (data.get("district") or "").strip()
        state = (data.get("state") or "Tamil Nadu").strip()
        if not crop_en or not market_name or not district:
            raise ValidationError("crop_en, market, and district are required.")

        min_p = Decimal(str(data.get("min_price") or 0))
        max_p = Decimal(str(data.get("max_price") or 0))
        modal_p = Decimal(str(data.get("modal_price") or 0))
        if min_p <= 0 or max_p <= 0 or modal_p <= 0:
            raise ValidationError("Prices must be positive.")

        slug = crop_en.lower().replace(" ", "-")
        crop = Crop.query.filter_by(slug=slug).first()
        if not crop:
            crop = Crop(slug=slug, name_ta=crop_ta, name_en=crop_en)
            db.session.add(crop)
            db.session.flush()

        loc = MarketLocation.query.filter_by(market_name=market_name, district=district, state=state).first()
        if not loc:
            loc = MarketLocation(market_name=market_name, district=district, state=state)
            db.session.add(loc)
            db.session.flush()

        src = PriceSource.query.filter_by(code="user_entry").first()
        if not src:
            src = PriceSource(code="user_entry", name="User Reported Market Price", is_official_api=False)
            db.session.add(src)
            db.session.flush()

        today = date.today()
        existing = MarketPrice.query.filter_by(
            crop_id=crop.id, market_location_id=loc.id, source_id=src.id, reported_date=today
        ).first()
        if existing:
            existing.min_price = min_p
            existing.max_price = max_p
            existing.modal_price = modal_p
        else:
            db.session.add(
                MarketPrice(
                    crop_id=crop.id,
                    market_location_id=loc.id,
                    source_id=src.id,
                    min_price=min_p,
                    max_price=max_p,
                    modal_price=modal_p,
                    reported_date=today,
                )
            )
        db.session.commit()
        return jsonify({"saved": True}), 201

    crop_q = (request.args.get("crop") or "").strip().lower()
    district_q = (request.args.get("district") or "").strip().lower()

    rows = (
        db.session.query(MarketPrice, Crop, MarketLocation, PriceSource)
        .join(Crop, MarketPrice.crop_id == Crop.id)
        .join(MarketLocation, MarketPrice.market_location_id == MarketLocation.id)
        .join(PriceSource, MarketPrice.source_id == PriceSource.id)
        .all()
    )
    prices = []
    for mp, crop, loc, src in rows:
        if crop_q and crop_q not in crop.name_en.lower() and crop_q not in crop.name_ta.lower():
            continue
        if district_q and district_q != "all" and district_q != loc.district.lower():
            continue
        prices.append(
            {
                "crop_ta": crop.name_ta,
                "crop_en": crop.name_en,
                "state": loc.state,
                "district": loc.district,
                "market": loc.market_name,
                "min_price": float(mp.min_price),
                "max_price": float(mp.max_price),
                "modal_price": float(mp.modal_price),
                "unit": mp.unit,
                "updated": mp.reported_date.isoformat(),
                "source": src.name,
            }
        )
    meta = AgmarknetMarketProvider().fetch_prices(crop_q, district_q)
    return jsonify(
        {
            "prices": prices,
            "is_demo": meta["is_demo"],
            "configured": meta["configured"],
            "notice": meta["notice"],
            "trend": [],
        }
    )


@farming_bp.route("/chat", methods=["GET", "POST"])
def chat():
    user = _optional_user()
    session = ChatSession.query.filter_by(user_id=user.id).first() if user else None
    if request.method == "GET":
        msgs = (
            ChatMessage.query.filter_by(session_id=session.id).order_by(ChatMessage.created_at.asc()).all()
            if session
            else []
        )
        return jsonify(
            {
                "messages": [{"id": str(m.id), "role": m.role, "content": m.content} for m in msgs],
                "gemini_configured": bool(os.environ.get("GEMINI_API_KEY")),
            }
        )

    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    language = data.get("language") or "ta"
    if not session and user:
        session = ChatSession(user_id=user.id, title="Farming Chat", language=language)
        db.session.add(session)
        db.session.flush()

    reply, is_demo, model_used = LLMProvider.generate_farming_reply(message, language)
    if session:
        db.session.add(ChatMessage(session_id=session.id, role="user", content=message, is_demo=False))
        db.session.add(
            ChatMessage(
                session_id=session.id, role="assistant", content=reply, model_used=model_used, is_demo=is_demo
            )
        )
        db.session.commit()

    return jsonify({"reply": reply, "is_demo": is_demo, "model": model_used})
