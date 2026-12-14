from flask import Blueprint, g, jsonify, request
from security.decorators import require_auth, require_roles
from services.order_service import create_multi_farmer_order, list_user_orders, update_seller_order_status
from services.payment_service import create_payment_intent, process_webhook
from services.product_service import create_listing, delete_listing, list_categories, search_listings, update_listing

market_bp = Blueprint("market_v1", __name__)


@market_bp.route("/categories", methods=["GET"])
def get_categories():
    return jsonify({"categories": list_categories()}), 200


@market_bp.route("/products", methods=["GET"])
def get_products():
    items, meta = search_listings(request.args)
    return jsonify({"products": items, "meta": meta}), 200


@market_bp.route("/products", methods=["POST"])
@require_roles("farmer")
def post_product():
    data = request.get_json(silent=True) or {}
    return jsonify({"product": create_listing(g.current_user, data)}), 201


@market_bp.route("/products/<listing_id>", methods=["PUT", "PATCH"])
@require_roles("farmer")
def patch_product(listing_id):
    data = request.get_json(silent=True) or {}
    return jsonify({"product": update_listing(g.current_user, listing_id, data)}), 200


@market_bp.route("/products/<listing_id>", methods=["DELETE"])
@require_roles("farmer")
def remove_product(listing_id):
    delete_listing(g.current_user, listing_id)
    return jsonify({"deleted": True, "id": listing_id}), 200


@market_bp.route("/orders", methods=["GET"])
@require_auth
def get_orders():
    scope = request.args.get("scope", "buyer")
    return jsonify({"orders": list_user_orders(g.current_user, scope=scope)}), 200


@market_bp.route("/orders", methods=["POST"])
@require_auth
def post_order():
    data = request.get_json(silent=True) or {}
    return jsonify(create_multi_farmer_order(g.current_user, data)), 201


@market_bp.route("/orders/<order_id>/status", methods=["PATCH"])
@market_bp.route("/seller-orders/<order_id>/status", methods=["PATCH"])
@require_auth
def patch_order_status(order_id):
    data = request.get_json(silent=True) or {}
    return jsonify(update_seller_order_status(g.current_user, order_id, data.get("status", ""))), 200


@market_bp.route("/payments/intent", methods=["POST"])
@require_auth
def post_payment_intent():
    data = request.get_json(silent=True) or {}
    idem_key = request.headers.get("Idempotency-Key") or data.get("idempotency_key", "")
    res = create_payment_intent(
        order_id=data.get("order_id", ""),
        idempotency_key=idem_key,
        method=data.get("method", "upi"),
        gateway=data.get("gateway", "razorpay"),
    )
    return jsonify(res), 201


@market_bp.route("/payments/webhooks/<gateway>", methods=["POST"])
def payment_webhook(gateway):
    sig = request.headers.get("X-Webhook-Signature", "")
    payload = request.get_json(silent=True) or {}
    return jsonify(process_webhook(gateway, request.get_data(), sig, payload)), 200
