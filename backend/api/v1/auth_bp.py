from flask import Blueprint, g, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt, get_jwt_identity, jwt_required
from extensions import limiter
from models import Farm, Farmer
from security.decorators import require_auth
from services.auth_service import (
    confirm_password_reset,
    confirm_verification,
    login_user,
    logout_user,
    register_user,
    request_password_reset,
    request_verification,
    serialize_user,
    soft_delete_user,
    update_user_language,
)

auth_bp = Blueprint("auth_v1", __name__)


@auth_bp.route("/auth/register", methods=["POST"])
@limiter.limit("20 per minute")
def register():
    data = request.get_json(silent=True) or {}
    return jsonify(register_user(data)), 201


@auth_bp.route("/auth/login", methods=["POST"])
@limiter.limit("30 per minute")
def login():
    data = request.get_json(silent=True) or {}
    return jsonify(login_user(data)), 200


@auth_bp.route("/auth/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    identity = get_jwt_identity()
    claims = {"roles": get_jwt().get("roles", [])}
    return jsonify({"access_token": create_access_token(identity=identity, additional_claims=claims)}), 200


@auth_bp.route("/auth/logout", methods=["POST"])
@require_auth
def logout():
    jti = get_jwt().get("jti", "")
    logout_user(jti, g.current_user.id)
    return jsonify({"logged_out": True}), 200


@auth_bp.route("/auth/me", methods=["GET"])
@require_auth
def me():
    farmer = Farmer.query.filter_by(user_id=g.current_user.id).first()
    farm_data = None
    if farmer:
        farm = Farm.query.filter_by(farmer_id=farmer.id, is_active=True).first()
        if farm:
            loc = farm.location
            soil = farm.soil_profiles[0] if farm.soil_profiles else None
            farm_data = {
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
    return jsonify({"user": serialize_user(g.current_user), "farm": farm_data}), 200


@auth_bp.route("/auth/language", methods=["PATCH"])
@require_auth
def change_language():
    data = request.get_json(silent=True) or {}
    lang = update_user_language(g.current_user, data.get("preferred_lang", "ta"))
    return jsonify({"preferred_lang": lang}), 200


@auth_bp.route("/users/me", methods=["DELETE"])
@require_auth
def delete_me():
    soft_delete_user(g.current_user)
    return jsonify({"deactivated": True}), 200


@auth_bp.route("/auth/password-reset/request", methods=["POST"])
@limiter.limit("10 per minute")
def password_reset_request():
    data = request.get_json(silent=True) or {}
    res = request_password_reset(data.get("email", ""))
    return jsonify({"sent": res["sent"], "dev_reset_token": res.get("dev_reset_token")}), 200


@auth_bp.route("/auth/password-reset/confirm", methods=["POST"])
def password_reset_confirm():
    data = request.get_json(silent=True) or {}
    return jsonify(confirm_password_reset(data.get("token", ""), data.get("new_password", ""))), 200


@auth_bp.route("/auth/verify/request", methods=["POST"])
@require_auth
def verify_request():
    data = request.get_json(silent=True) or {}
    return jsonify(request_verification(g.current_user, data.get("channel", "email"))), 200


@auth_bp.route("/auth/verify/confirm", methods=["POST"])
@require_auth
def verify_confirm():
    data = request.get_json(silent=True) or {}
    return jsonify(confirm_verification(g.current_user, data.get("channel", "email"), data.get("otp", ""))), 200
