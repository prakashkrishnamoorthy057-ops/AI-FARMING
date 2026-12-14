import uuid
from datetime import datetime, timezone
from decimal import Decimal
from flask import current_app
from errors.exceptions import NotFoundError, UnauthorizedError, ValidationError, parse_uuid
from extensions import db
from integrations.providers import PaymentGatewayProvider
from models import (
    InventoryItem,
    Order,
    Payment,
    PaymentTransaction,
    PaymentWebhookEvent,
    StockMovement,
    StockReservation,
)


def create_payment_intent(order_id: str, idempotency_key: str, method: str = "upi", gateway: str = "razorpay") -> dict:
    if not idempotency_key:
        raise ValidationError("Idempotency-Key header is required.")

    existing = Payment.query.filter_by(idempotency_key=idempotency_key).first()
    if existing:
        return {
            "payment_id": str(existing.id),
            "gateway_order_id": existing.gateway_order_id,
            "amount": float(existing.amount),
            "status": existing.status,
        }

    order = db.session.get(Order, parse_uuid(order_id, "order_id"))
    if not order:
        raise NotFoundError("Order not found.")

    gw_order_id = f"gw_{uuid.uuid4().hex[:12]}"
    payment = Payment(
        order_id=order.id,
        idempotency_key=idempotency_key,
        gateway=gateway,
        amount=order.total_amount,
        method=method,
        status="created",
        gateway_order_id=gw_order_id,
    )
    db.session.add(payment)
    db.session.commit()
    return {
        "payment_id": str(payment.id),
        "gateway_order_id": gw_order_id,
        "amount": float(payment.amount),
        "status": payment.status,
    }


def process_webhook(gateway: str, raw_body: bytes, signature: str, payload: dict) -> dict:
    secret = current_app.config.get("PAYMENT_WEBHOOK_SECRET", "")
    if not PaymentGatewayProvider.verify_webhook_signature(raw_body, signature, secret):
        raise UnauthorizedError("Invalid webhook signature.")

    event_id = payload.get("event_id")
    if not event_id:
        raise ValidationError("Missing event_id.")

    if PaymentWebhookEvent.query.filter_by(event_id=event_id).first():
        return {"processed": True, "duplicate": True}

    gw_order_id = payload.get("gateway_order_id")
    payment = Payment.query.filter_by(gateway_order_id=gw_order_id).first()

    event = PaymentWebhookEvent(
        gateway=gateway,
        event_id=event_id,
        event_type=payload.get("event_type", "payment.captured"),
        payment_id=payment.id if payment else None,
        payload=payload,
        processed_at=datetime.now(timezone.utc),
    )
    db.session.add(event)

    if payment and payload.get("event_type") == "payment.captured":
        payment.status = "captured"
        db.session.add(
            PaymentTransaction(
                payment_id=payment.id,
                gateway_txn_id=payload.get("gateway_txn_id", f"txn_{uuid.uuid4().hex[:10]}"),
                txn_type="capture",
                amount=payment.amount,
                status="captured",
                raw_safe_metadata={"method": payment.method},
            )
        )
        order = db.session.get(Order, payment.order_id)
        if order:
            order.payment_status = "paid"
            # Commit active stock reservations
            reservations = StockReservation.query.filter_by(order_id=order.id, status="active").all()
            for res in reservations:
                res.status = "committed"
                inv = db.session.get(InventoryItem, res.inventory_id)
                if inv:
                    inv.reserved_qty = max(Decimal("0"), inv.reserved_qty - res.quantity)
                    inv.version += 1
                    db.session.add(
                        StockMovement(
                            inventory_id=inv.id,
                            movement_type="commit_sale",
                            quantity_delta=Decimal("0"),
                            reference_type="payment",
                            reference_id=payment.id,
                        )
                    )

    db.session.commit()
    return {"processed": True, "duplicate": False}
