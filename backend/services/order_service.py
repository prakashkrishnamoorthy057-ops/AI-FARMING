import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy.orm import selectinload
from errors.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError, parse_uuid
from extensions import db
from models import (
    Buyer,
    Farmer,
    InventoryItem,
    Notification,
    Order,
    OrderItem,
    OrderStatusHistory,
    ProductListing,
    SellerOrder,
    StockMovement,
    StockReservation,
    User,
)

VALID_STATUSES = {
    "Pending",
    "Confirmed",
    "Preparing",
    "Ready for Pickup",
    "Shipped",
    "Delivered",
    "Cancelled",
}

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "Pending": {"Confirmed", "Cancelled"},
    "Confirmed": {"Preparing", "Cancelled"},
    "Preparing": {"Ready for Pickup", "Shipped", "Cancelled"},
    "Ready for Pickup": {"Delivered", "Cancelled"},
    "Shipped": {"Delivered", "Cancelled"},
    "Delivered": set(),
    "Cancelled": set(),
}


def create_multi_farmer_order(user: User, data: dict) -> dict:
    items_input = data.get("items") or []
    if not items_input:
        raise ValidationError("Order must contain at least one item.")

    buyer = Buyer.query.filter_by(user_id=user.id).first()
    if not buyer:
        buyer = Buyer(user_id=user.id, buyer_type="individual")
        db.session.add(buyer)
        db.session.flush()

    delivery_address = (data.get("delivery_address") or "").strip() or "Direct Pickup / Local Address"
    delivery_mode = data.get("delivery_mode") or "Delivery"
    if delivery_mode not in ("Delivery", "Pickup"):
        delivery_mode = "Delivery"
    notes = (data.get("notes") or "").strip()

    # Aggregate requested quantities by listing_id and sort deterministically to avoid deadlocks
    qty_by_listing: dict[uuid.UUID, Decimal] = defaultdict(Decimal)
    for entry in items_input:
        try:
            lid = uuid.UUID(str(entry["product_id"]))
            qty = Decimal(str(entry["quantity"]))
        except Exception:
            raise ValidationError("Invalid product_id or quantity.")
        if qty <= 0:
            raise ValidationError("Quantity must be greater than zero.")
        qty_by_listing[lid] += qty

    sorted_lids = sorted(qty_by_listing.keys(), key=lambda x: str(x))
    listings = (
        ProductListing.query.filter(ProductListing.id.in_(sorted_lids), ProductListing.deleted_at.is_(None))
        .order_by(ProductListing.id.asc())
        .all()
    )
    listing_map = {l.id: l for l in listings}
    if len(listing_map) != len(sorted_lids):
        raise NotFoundError("One or more products were not found.")

    # Row-level lock on inventory_items in deterministic order
    inventories = (
        InventoryItem.query.filter(InventoryItem.listing_id.in_(sorted_lids))
        .order_by(InventoryItem.listing_id.asc())
        .with_for_update()
        .all()
    )
    inv_map = {inv.listing_id: inv for inv in inventories}

    total_amount = Decimal("0.00")
    by_farmer: dict[uuid.UUID, list[tuple[ProductListing, InventoryItem, Decimal, Decimal]]] = defaultdict(list)

    for lid in sorted_lids:
        listing = listing_map[lid]
        inv = inv_map.get(lid)
        qty = qty_by_listing[lid]
        if not inv:
            raise ConflictError("Inventory record missing for product.")
        if qty < listing.min_order_qty:
            raise ValidationError(f"Minimum order is {listing.min_order_qty} {listing.unit}.")
        if qty > inv.available_qty:
            raise ConflictError(f"Insufficient stock. Available: {inv.available_qty} {listing.unit}.")
        line_total = (qty * listing.price_per_unit).quantize(Decimal("0.01"))
        total_amount += line_total
        by_farmer[listing.farmer_id].append((listing, inv, qty, line_total))

    order_num = f"ORD-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    order = Order(
        order_number=order_num,
        buyer_id=buyer.id,
        total_amount=total_amount,
        shipping_address_snapshot={"address": delivery_address, "mode": delivery_mode},
        notes=notes,
    )
    db.session.add(order)
    db.session.flush()

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    seller_orders_out = []

    for idx, (farmer_id, farmer_items) in enumerate(by_farmer.items(), start=1):
        sub_total = sum(x[3] for x in farmer_items)
        sub_order = SellerOrder(
            order_id=order.id,
            farmer_id=farmer_id,
            sub_order_number=f"{order_num}-S{idx}",
            subtotal_amount=sub_total,
            status="Pending",
            delivery_mode=delivery_mode,
        )
        db.session.add(sub_order)
        db.session.flush()
        db.session.add(
            OrderStatusHistory(
                seller_order_id=sub_order.id,
                from_status=None,
                to_status="Pending",
                changed_by=user.id,
                remarks="Order created and stock reserved",
            )
        )

        farmer = db.session.get(Farmer, farmer_id)
        for listing, inv, qty, line_total in farmer_items:
            trans = {t.lang_code: t.name for t in listing.product.translations}
            name_ta = trans.get("ta", "")
            name_en = trans.get("en", "")

            db.session.add(
                OrderItem(
                    seller_order_id=sub_order.id,
                    listing_id=listing.id,
                    product_name_ta_snapshot=name_ta or name_en,
                    product_name_en_snapshot=name_en or name_ta,
                    unit_snapshot=listing.unit,
                    quantity=qty,
                    unit_price_snapshot=listing.price_per_unit,
                    line_total=line_total,
                )
            )
            inv.available_qty -= qty
            inv.reserved_qty += qty
            inv.version += 1

            db.session.add(
                StockReservation(
                    inventory_id=inv.id,
                    order_id=order.id,
                    quantity=qty,
                    status="active",
                    expires_at=expires_at,
                )
            )
            db.session.add(
                StockMovement(
                    inventory_id=inv.id,
                    movement_type="reserve",
                    quantity_delta=-qty,
                    reference_type="order",
                    reference_id=order.id,
                    created_by=user.id,
                )
            )

        if farmer:
            db.session.add(
                Notification(
                    user_id=farmer.user_id,
                    type="order",
                    title_ta="புதிய ஆர்டர் பெறப்பட்டது",
                    title_en="New Order Received",
                    message_ta=f"{user.full_name} புதிய ஆர்டர் ({sub_order.sub_order_number}) செய்துள்ளார் (₹{sub_total}).",
                    message_en=f"{user.full_name} placed sub-order {sub_order.sub_order_number} (₹{sub_total}).",
                    reference_type="seller_order",
                    reference_id=sub_order.id,
                )
            )
        seller_orders_out.append(str(sub_order.id))

    db.session.commit()
    return {
        "order_id": str(order.id),
        "order_number": order.order_number,
        "seller_order_ids": seller_orders_out,
        "total_amount": float(total_amount),
        "status": "Pending",
    }


def list_user_orders(user: User, scope: str = "buyer") -> list[dict]:
    results = []
    if scope == "farmer":
        farmer = Farmer.query.filter_by(user_id=user.id).first()
        if not farmer:
            return []
        subs = (
            SellerOrder.query.options(
                selectinload(SellerOrder.items),
                selectinload(SellerOrder.parent_order),
            )
            .filter_by(farmer_id=farmer.id)
            .order_by(SellerOrder.created_at.desc())
            .all()
        )
        for sub in subs:
            parent = sub.parent_order
            buyer = db.session.get(Buyer, parent.buyer_id)
            buyer_user = db.session.get(User, buyer.user_id) if buyer else None
            results.append(_serialize_seller_order(sub, parent, buyer_user))
    else:
        buyer = Buyer.query.filter_by(user_id=user.id).first()
        if not buyer:
            return []
        orders = (
            Order.query.options(selectinload(Order.seller_orders).selectinload(SellerOrder.items))
            .filter_by(buyer_id=buyer.id)
            .order_by(Order.created_at.desc())
            .all()
        )
        for ord_obj in orders:
            for sub in ord_obj.seller_orders:
                results.append(_serialize_seller_order(sub, ord_obj, user))
    return results


def _serialize_seller_order(sub: SellerOrder, parent: Order, buyer_user: User | None) -> dict:
    farmer = db.session.get(Farmer, sub.farmer_id)
    farmer_user = db.session.get(User, farmer.user_id) if farmer else None
    items_out = []
    for item in sub.items:
        listing = db.session.get(ProductListing, item.listing_id)
        img = next((i.image_url for i in listing.images if i.is_primary), "") if listing else ""
        items_out.append(
            {
                "id": str(item.id),
                "product_id": str(item.listing_id),
                "name_ta": item.product_name_ta_snapshot,
                "name_en": item.product_name_en_snapshot,
                "unit": item.unit_snapshot,
                "quantity": float(item.quantity),
                "unit_price": float(item.unit_price_snapshot),
                "subtotal": float(item.line_total),
                "image_url": img,
                "farmer_name": farmer_user.full_name if farmer_user else "Farmer",
            }
        )
    addr = parent.shipping_address_snapshot or {}
    return {
        "id": str(sub.id),
        "parent_order_id": str(parent.id),
        "order_number": sub.sub_order_number,
        "buyer_name": buyer_user.full_name if buyer_user else "Buyer",
        "buyer_phone": buyer_user.phone if buyer_user else "",
        "total_amount": float(sub.subtotal_amount),
        "status": sub.status,
        "delivery_mode": sub.delivery_mode,
        "delivery_address": addr.get("address", ""),
        "notes": parent.notes or "",
        "created_at": sub.created_at.isoformat(),
        "items": items_out,
    }


def update_seller_order_status(user: User, seller_order_id: str, new_status: str) -> dict:
    if new_status not in VALID_STATUSES:
        raise ValidationError(f"Invalid status. Allowed: {sorted(VALID_STATUSES)}")

    sub = db.session.get(SellerOrder, parse_uuid(seller_order_id, "order_id"))
    if not sub:
        raise NotFoundError("Order not found.")

    farmer = Farmer.query.filter_by(user_id=user.id).first()
    buyer = Buyer.query.filter_by(user_id=user.id).first()
    is_farmer_owner = bool(farmer and sub.farmer_id == farmer.id)
    is_buyer_owner = bool(buyer and sub.parent_order.buyer_id == buyer.id)
    if not (is_farmer_owner or is_buyer_owner):
        raise ForbiddenError("Not authorized to update this order.")

    # Buyers may only cancel their own order; only the farmer can advance fulfillment
    if not is_farmer_owner and new_status != "Cancelled":
        raise ForbiddenError("Buyers can only cancel orders.")

    old_status = sub.status
    if new_status not in ALLOWED_TRANSITIONS.get(old_status, set()):
        raise ConflictError(f"Cannot transition order from '{old_status}' to '{new_status}'.")
    if new_status == "Cancelled" and old_status != "Cancelled":
        # Release active reservations and restore available stock
        for item in sub.items:
            inv = InventoryItem.query.filter_by(listing_id=item.listing_id).with_for_update().first()
            if inv:
                res = StockReservation.query.filter_by(
                    inventory_id=inv.id, order_id=sub.order_id, status="active"
                ).first()
                if res:
                    res.status = "released"
                    inv.reserved_qty = max(Decimal("0"), inv.reserved_qty - item.quantity)
                inv.available_qty += item.quantity
                inv.version += 1
                db.session.add(
                    StockMovement(
                        inventory_id=inv.id,
                        movement_type="release",
                        quantity_delta=item.quantity,
                        reference_type="seller_order",
                        reference_id=sub.id,
                        created_by=user.id,
                    )
                )

    sub.status = new_status
    db.session.add(
        OrderStatusHistory(
            seller_order_id=sub.id,
            from_status=old_status,
            to_status=new_status,
            changed_by=user.id,
        )
    )
    db.session.commit()
    return {"order_id": str(sub.id), "status": sub.status}
