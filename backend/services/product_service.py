import uuid
from datetime import date
from decimal import Decimal
from sqlalchemy import or_
from sqlalchemy.orm import selectinload
from errors.exceptions import ForbiddenError, NotFoundError, ValidationError, parse_uuid
from extensions import db
from models import (
    Category,
    Farm,
    FarmLocation,
    Farmer,
    InventoryItem,
    Product,
    ProductImage,
    ProductListing,
    ProductTranslation,
    StockAdjustment,
    StockMovement,
    User,
)


def serialize_listing(listing: ProductListing) -> dict:
    prod_trans = {t.lang_code: t for t in listing.product.translations}
    cat = db.session.get(Category, listing.product.category_id)
    cat_trans = {t.lang_code: t for t in cat.translations} if cat else {}
    primary_img = next((img.image_url for img in listing.images if img.is_primary), None)
    if not primary_img and listing.images:
        primary_img = listing.images[0].image_url

    farm = db.session.get(Farm, listing.farm_id)
    loc = farm.location if farm else None
    farmer = listing.farmer or db.session.get(Farmer, listing.farmer_id)
    farmer_user = farmer.user if farmer else None

    ta_t = prod_trans.get("ta")
    en_t = prod_trans.get("en")
    inv = listing.inventory

    return {
        "id": str(listing.id),
        "farmer_id": str(listing.farmer_id),
        "farmer_user_id": str(farmer.user_id) if farmer else None,
        "category_id": str(listing.product.category_id),
        "category_slug": cat.slug if cat else "",
        "category_name_ta": cat_trans.get("ta").name if cat_trans.get("ta") else "",
        "category_name_en": cat_trans.get("en").name if cat_trans.get("en") else "",
        "farmer_name": farmer_user.full_name if farmer_user else "Farmer",
        "farmer_phone": farmer_user.phone if farmer_user else "",
        "name_ta": ta_t.name if ta_t else (en_t.name if en_t else ""),
        "name_en": en_t.name if en_t else (ta_t.name if ta_t else ""),
        "description_ta": ta_t.description if ta_t else "",
        "description_en": en_t.description if en_t else "",
        "image_url": primary_img or "https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=800&q=80",
        "quantity_available": float(inv.available_qty) if inv else 0.0,
        "reserved_qty": float(inv.reserved_qty) if inv else 0.0,
        "unit": listing.unit,
        "price_per_unit": float(listing.price_per_unit),
        "min_order": float(listing.min_order_qty),
        "grade": listing.grade,
        "harvest_date": listing.harvest_date.isoformat() if listing.harvest_date else "",
        "farm_location": f"{loc.village_or_town}, {loc.district}" if loc else "Tamil Nadu",
        "delivery_mode": listing.delivery_mode,
        "is_active": listing.is_active,
        "created_at": listing.created_at.isoformat(),
    }


def list_categories() -> list[dict]:
    cats = Category.query.filter_by(is_active=True).order_by(Category.sort_order.asc()).all()
    results = []
    for c in cats:
        trans = {t.lang_code: t.name for t in c.translations}
        results.append(
            {
                "id": str(c.id),
                "slug": c.slug,
                "name_ta": trans.get("ta", c.slug),
                "name_en": trans.get("en", c.slug),
                "sort_order": c.sort_order,
            }
        )
    return results


def search_listings(params: dict) -> tuple[list[dict], dict]:
    q = (params.get("q") or "").strip()
    cat_slug = (params.get("category") or "").strip()
    location = (params.get("location") or "").strip()
    farmer_user_id = params.get("farmer_id")
    min_price = params.get("min_price")
    max_price = params.get("max_price")
    page = max(int(params.get("page") or 1), 1)
    per_page = min(max(int(params.get("per_page") or 24), 1), 100)

    query = (
        ProductListing.query.options(
            selectinload(ProductListing.product).selectinload(Product.translations),
            selectinload(ProductListing.images),
            selectinload(ProductListing.inventory),
            selectinload(ProductListing.farmer).selectinload(Farmer.user),
        )
        .join(Product, ProductListing.product_id == Product.id)
        .join(Category, Product.category_id == Category.id)
        .join(Farm, ProductListing.farm_id == Farm.id)
        .outerjoin(FarmLocation, Farm.id == FarmLocation.farm_id)
        .filter(
            ProductListing.is_active.is_(True),
            ProductListing.deleted_at.is_(None),
            ProductListing.moderation_status == "approved",
        )
    )

    if q:
        like_q = f"%{q}%"
        matching_prod_ids = db.select(ProductTranslation.product_id).filter(
            or_(ProductTranslation.name.ilike(like_q), ProductTranslation.description.ilike(like_q))
        )
        query = query.filter(
            or_(
                ProductListing.product_id.in_(matching_prod_ids),
                FarmLocation.village_or_town.ilike(like_q),
                FarmLocation.district.ilike(like_q),
            )
        )

    if cat_slug and cat_slug != "all":
        query = query.filter(Category.slug == cat_slug)
    if location:
        like_loc = f"%{location}%"
        query = query.filter(or_(FarmLocation.village_or_town.ilike(like_loc), FarmLocation.district.ilike(like_loc)))
    if farmer_user_id:
        try:
            f_uid = uuid.UUID(str(farmer_user_id))
            farmer = Farmer.query.filter_by(user_id=f_uid).first()
            if farmer:
                query = query.filter(ProductListing.farmer_id == farmer.id)
            else:
                return [], {"page": page, "per_page": per_page, "total": 0}
        except ValueError:
            pass
    if min_price is not None:
        query = query.filter(ProductListing.price_per_unit >= Decimal(str(min_price)))
    if max_price is not None:
        query = query.filter(ProductListing.price_per_unit <= Decimal(str(max_price)))

    total = query.count()
    items = (
        query.order_by(ProductListing.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    return [serialize_listing(item) for item in items], {"page": page, "per_page": per_page, "total": total}


def create_listing(user: User, data: dict) -> dict:
    farmer = Farmer.query.filter_by(user_id=user.id).first()
    if not farmer:
        raise ForbiddenError("Only registered farmers can create product listings.")
    farm = Farm.query.filter_by(farmer_id=farmer.id, is_active=True).first()
    if not farm:
        raise ValidationError("Please create a farm profile before listing products.")

    name_ta = (data.get("name_ta") or "").strip()
    name_en = (data.get("name_en") or "").strip()
    if not name_ta and not name_en:
        raise ValidationError("Product name in Tamil or English is required.")
    name_ta = name_ta or name_en
    name_en = name_en or name_ta

    cat_id_raw = data.get("category_id")
    if not cat_id_raw:
        raise ValidationError("Category ID is required.")
    cat_uuid = parse_uuid(cat_id_raw, "category_id")
    cat = db.session.get(Category, cat_uuid)
    if not cat:
        raise NotFoundError("Category not found.")

    price = Decimal(str(data.get("price_per_unit") or 0))
    qty = Decimal(str(data.get("quantity_available") or 0))
    min_order = Decimal(str(data.get("min_order") or 1))
    if price <= 0 or qty < 0 or min_order <= 0:
        raise ValidationError("Price and min_order must be positive; quantity cannot be negative.")

    unit = data.get("unit") or "Kilogram"
    if unit not in ("Kilogram", "Gram", "Quintal", "Bag", "Piece", "Litre"):
        raise ValidationError("Invalid unit. Allowed: Kilogram, Gram, Quintal, Bag, Piece, Litre.")

    delivery_mode = data.get("delivery_mode") or "Both"
    if delivery_mode not in ("Delivery", "Pickup", "Both"):
        raise ValidationError("Invalid delivery_mode. Allowed: Delivery, Pickup, Both.")

    prod = Product(category_id=cat.id, is_custom=True, created_by_user_id=user.id)
    db.session.add(prod)
    db.session.flush()
    db.session.add_all(
        [
            ProductTranslation(product_id=prod.id, lang_code="ta", name=name_ta, description=data.get("description_ta") or ""),
            ProductTranslation(product_id=prod.id, lang_code="en", name=name_en, description=data.get("description_en") or ""),
        ]
    )

    h_date = None
    if data.get("harvest_date"):
        try:
            h_date = date.fromisoformat(str(data["harvest_date"]))
        except ValueError:
            pass

    listing = ProductListing(
        farmer_id=farmer.id,
        farm_id=farm.id,
        product_id=prod.id,
        unit=unit,
        price_per_unit=price,
        min_order_qty=min_order,
        grade=data.get("grade") or "Grade A",
        harvest_date=h_date,
        delivery_mode=delivery_mode,
    )
    db.session.add(listing)
    db.session.flush()

    img_url = data.get("image_url") or "https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=800&q=80"
    db.session.add(ProductImage(product_listing_id=listing.id, image_url=img_url, is_primary=True))

    inv = InventoryItem(listing_id=listing.id, available_qty=qty)
    db.session.add(inv)
    db.session.flush()
    db.session.add(
        StockMovement(
            inventory_id=inv.id,
            movement_type="initial",
            quantity_delta=qty,
            reference_type="listing",
            reference_id=listing.id,
            created_by=user.id,
        )
    )
    db.session.commit()
    return serialize_listing(listing)


def update_listing(user: User, listing_id: str, data: dict) -> dict:
    listing = db.session.get(ProductListing, parse_uuid(listing_id, "listing_id"))
    if not listing or listing.deleted_at is not None:
        raise NotFoundError("Product listing not found.")
    farmer = Farmer.query.filter_by(user_id=user.id).first()
    if not farmer or listing.farmer_id != farmer.id:
        raise ForbiddenError("You can only edit your own listings.")

    if "price_per_unit" in data and data["price_per_unit"] is not None:
        price = Decimal(str(data["price_per_unit"]))
        if price <= 0:
            raise ValidationError("Price must be positive.")
        listing.price_per_unit = price

    if "quantity_available" in data and data["quantity_available"] is not None:
        new_qty = Decimal(str(data["quantity_available"]))
        if new_qty < 0:
            raise ValidationError("Stock cannot be negative.")
        inv = listing.inventory
        prev_qty = inv.available_qty
        inv.available_qty = new_qty
        inv.version += 1
        db.session.add(
            StockAdjustment(
                inventory_id=inv.id,
                adjusted_by=user.id,
                previous_qty=prev_qty,
                new_qty=new_qty,
                reason=data.get("reason") or "Farmer stock update",
            )
        )
        db.session.add(
            StockMovement(
                inventory_id=inv.id,
                movement_type="adjustment",
                quantity_delta=new_qty - prev_qty,
                reference_type="listing",
                reference_id=listing.id,
                created_by=user.id,
            )
        )

    db.session.commit()
    return serialize_listing(listing)


def delete_listing(user: User, listing_id: str):
    from datetime import datetime, timezone

    listing = db.session.get(ProductListing, parse_uuid(listing_id, "listing_id"))
    if not listing or listing.deleted_at is not None:
        raise NotFoundError("Product listing not found.")
    farmer = Farmer.query.filter_by(user_id=user.id).first()
    if not farmer or listing.farmer_id != farmer.id:
        raise ForbiddenError("You can only delete your own listings.")
    listing.is_active = False
    listing.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
