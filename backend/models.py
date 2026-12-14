import uuid
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB, TSVECTOR
from sqlalchemy.orm import relationship

db = SQLAlchemy()

# Portable JSONB/INET/TSVECTOR types that compile cleanly on both PostgreSQL and SQLite
JSONType = JSON().with_variant(JSONB, "postgresql")
INETType = String(45).with_variant(INET, "postgresql")
TSVectorType = Text().with_variant(TSVECTOR, "postgresql")


def utcnow():
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


# ==================== MODULE A: USER MANAGEMENT ====================


class User(db.Model, TimestampMixin):
    __tablename__ = "users"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name = Column(String(150), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    password_hash = Column(Text, nullable=False)
    preferred_lang = Column(String(10), nullable=False, default="ta")
    status = Column(String(20), nullable=False, default="active")
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    phone_verified_at = Column(DateTime(timezone=True), nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint("email IS NOT NULL OR phone IS NOT NULL", name="ck_users_email_or_phone"),
        CheckConstraint("preferred_lang IN ('ta', 'en')", name="ck_users_preferred_lang"),
        CheckConstraint("status IN ('active', 'suspended', 'deactivated')", name="ck_users_status"),
        Index(
            "uq_users_email_active",
            text("LOWER(email)"),
            unique=True,
            postgresql_where=text("deleted_at IS NULL AND email IS NOT NULL"),
        ),
        Index(
            "uq_users_phone_active",
            "phone",
            unique=True,
            postgresql_where=text("deleted_at IS NULL AND phone IS NOT NULL"),
        ),
    )

    roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    farmer_profile = relationship("Farmer", back_populates="user", uselist=False)
    buyer_profile = relationship("Buyer", back_populates="user", uselist=False)


class Role(db.Model):
    __tablename__ = "roles"

    id = Column(SmallInteger, primary_key=True)
    code = Column(String(30), unique=True, nullable=False)
    description = Column(Text, nullable=False)

    users = relationship("UserRole", back_populates="role")


class UserRole(db.Model):
    __tablename__ = "user_roles"

    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role_id = Column(SmallInteger, ForeignKey("roles.id"), primary_key=True)
    assigned_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    user = relationship("User", back_populates="roles")
    role = relationship("Role", back_populates="users")


class UserSession(db.Model):
    __tablename__ = "user_sessions"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    refresh_token_hash = Column(Text, unique=True, nullable=False)
    device_info = Column(Text, nullable=True)
    ip_address = Column(INETType, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        Index("idx_sessions_user_active", "user_id", "expires_at", postgresql_where=text("revoked_at IS NULL")),
    )

    user = relationship("User", back_populates="sessions")


class VerificationRecord(db.Model):
    __tablename__ = "verification_records"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    channel = Column(String(10), nullable=False)
    target = Column(String(255), nullable=False)
    otp_hash = Column(Text, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    attempts = Column(SmallInteger, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (CheckConstraint("channel IN ('email', 'phone')", name="ck_verification_channel"),)


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(Text, unique=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


# ==================== MODULE B: FARMER MANAGEMENT ====================


class Farmer(db.Model, TimestampMixin):
    __tablename__ = "farmers"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False)
    kyc_status = Column(String(20), nullable=False, default="pending")
    fpo_affiliation = Column(String(150), nullable=True)
    bio_ta = Column(Text, nullable=True)
    bio_en = Column(Text, nullable=True)

    __table_args__ = (CheckConstraint("kyc_status IN ('pending', 'verified', 'rejected')", name="ck_farmers_kyc"),)

    user = relationship("User", back_populates="farmer_profile")
    farms = relationship("Farm", back_populates="farmer")
    listings = relationship("ProductListing", back_populates="farmer")


class Farm(db.Model, TimestampMixin):
    __tablename__ = "farms"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farmer_id = Column(Uuid(as_uuid=True), ForeignKey("farmers.id", ondelete="RESTRICT"), nullable=False)
    farm_name = Column(String(150), nullable=False)
    land_size_acres = Column(Numeric(8, 2), nullable=False)
    irrigation_type = Column(String(60), nullable=False)
    organic_certified = Column(Boolean, nullable=False, default=False)
    is_active = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint("land_size_acres > 0", name="ck_farms_size_positive"),
        Index("idx_farms_farmer", "farmer_id"),
    )

    farmer = relationship("Farmer", back_populates="farms")
    location = relationship("FarmLocation", back_populates="farm", uselist=False, cascade="all, delete-orphan")
    soil_profiles = relationship("SoilProfile", back_populates="farm", cascade="all, delete-orphan")


class FarmLocation(db.Model):
    __tablename__ = "farm_locations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farm_id = Column(Uuid(as_uuid=True), ForeignKey("farms.id", ondelete="CASCADE"), unique=True, nullable=False)
    address_line = Column(Text, nullable=True)
    village_or_town = Column(String(120), nullable=False)
    district = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False, default="Tamil Nadu")
    pincode = Column(String(10), nullable=True)
    latitude = Column(Numeric(9, 6), nullable=True)
    longitude = Column(Numeric(9, 6), nullable=True)

    __table_args__ = (Index("idx_farm_loc_district_state", "state", "district"),)

    farm = relationship("Farm", back_populates="location")


class SoilProfile(db.Model):
    __tablename__ = "soil_profiles"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farm_id = Column(Uuid(as_uuid=True), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    soil_type = Column(String(60), nullable=False)
    soil_ph = Column(Numeric(4, 2), nullable=True)
    nitrogen_level = Column(String(20), nullable=True)
    phosphorus_level = Column(String(20), nullable=True)
    potassium_level = Column(String(20), nullable=True)
    tested_at = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (CheckConstraint("soil_ph IS NULL OR (soil_ph >= 0 AND soil_ph <= 14)", name="ck_soil_ph_range"),)

    farm = relationship("Farm", back_populates="soil_profiles")


class FarmCrop(db.Model):
    __tablename__ = "farm_crops"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farm_id = Column(Uuid(as_uuid=True), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    crop_id = Column(Uuid(as_uuid=True), ForeignKey("crops.id"), nullable=False)
    season = Column(String(40), nullable=False)
    sowing_date = Column(Date, nullable=True)
    expected_harvest_date = Column(Date, nullable=True)
    area_acres = Column(Numeric(8, 2), nullable=True)
    status = Column(String(20), nullable=False, default="active")

    __table_args__ = (CheckConstraint("status IN ('planned', 'active', 'harvested')", name="ck_farm_crops_status"),)


# ==================== MODULE C: BUYER MANAGEMENT ====================


class Buyer(db.Model, TimestampMixin):
    __tablename__ = "buyers"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False)
    buyer_type = Column(String(20), nullable=False, default="individual")

    __table_args__ = (
        CheckConstraint("buyer_type IN ('individual', 'wholesale', 'retailer')", name="ck_buyers_type"),
    )

    user = relationship("User", back_populates="buyer_profile")
    addresses = relationship("BuyerAddress", back_populates="buyer", cascade="all, delete-orphan")
    business_profile = relationship("BuyerBusinessProfile", back_populates="buyer", uselist=False)


class BuyerAddress(db.Model):
    __tablename__ = "buyer_addresses"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    buyer_id = Column(Uuid(as_uuid=True), ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False)
    label = Column(String(50), nullable=False, default="Home")
    recipient_name = Column(String(150), nullable=False)
    phone = Column(String(20), nullable=False)
    address_line1 = Column(Text, nullable=False)
    address_line2 = Column(Text, nullable=True)
    city = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False, default="Tamil Nadu")
    pincode = Column(String(10), nullable=False)
    is_default = Column(Boolean, nullable=False, default=False)

    buyer = relationship("Buyer", back_populates="addresses")


class BuyerBusinessProfile(db.Model):
    __tablename__ = "buyer_business_profiles"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    buyer_id = Column(Uuid(as_uuid=True), ForeignKey("buyers.id", ondelete="CASCADE"), unique=True, nullable=False)
    business_name = Column(String(200), nullable=False)
    gstin = Column(String(20), nullable=True)
    fssai_license = Column(String(30), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    buyer = relationship("Buyer", back_populates="business_profile")


# ==================== MODULE D: PRODUCT MANAGEMENT ====================


class Category(db.Model):
    __tablename__ = "categories"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    parent_id = Column(Uuid(as_uuid=True), ForeignKey("categories.id"), nullable=True)
    slug = Column(String(80), unique=True, nullable=False)
    sort_order = Column(SmallInteger, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)

    translations = relationship("CategoryTranslation", back_populates="category", cascade="all, delete-orphan")


class CategoryTranslation(db.Model):
    __tablename__ = "category_translations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category_id = Column(Uuid(as_uuid=True), ForeignKey("categories.id", ondelete="CASCADE"), nullable=False)
    lang_code = Column(String(10), nullable=False)
    name = Column(String(150), nullable=False)

    __table_args__ = (UniqueConstraint("category_id", "lang_code", name="uq_cat_trans_lang"),)

    category = relationship("Category", back_populates="translations")


class Product(db.Model, TimestampMixin):
    __tablename__ = "products"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category_id = Column(Uuid(as_uuid=True), ForeignKey("categories.id"), nullable=False)
    sku_code = Column(String(60), unique=True, nullable=True)
    is_custom = Column(Boolean, nullable=False, default=False)
    created_by_user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)

    translations = relationship("ProductTranslation", back_populates="product", cascade="all, delete-orphan")
    listings = relationship("ProductListing", back_populates="product")


class ProductTranslation(db.Model):
    __tablename__ = "product_translations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    lang_code = Column(String(10), nullable=False)
    name = Column(String(180), nullable=False)
    description = Column(Text, nullable=True)
    search_vector = Column(TSVectorType, nullable=True)

    __table_args__ = (
        UniqueConstraint("product_id", "lang_code", name="uq_prod_trans_lang"),
        Index("idx_prod_trans_name_lookup", "lang_code", "name"),
    )

    product = relationship("Product", back_populates="translations")


class ProductListing(db.Model, TimestampMixin):
    __tablename__ = "product_listings"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farmer_id = Column(Uuid(as_uuid=True), ForeignKey("farmers.id", ondelete="RESTRICT"), nullable=False)
    farm_id = Column(Uuid(as_uuid=True), ForeignKey("farms.id", ondelete="RESTRICT"), nullable=False)
    product_id = Column(Uuid(as_uuid=True), ForeignKey("products.id"), nullable=False)
    unit = Column(String(20), nullable=False)
    price_per_unit = Column(Numeric(12, 2), nullable=False)
    min_order_qty = Column(Numeric(12, 3), nullable=False, default=1)
    grade = Column(String(50), nullable=False, default="Grade A")
    harvest_date = Column(Date, nullable=True)
    is_seasonal = Column(Boolean, nullable=False, default=False)
    delivery_mode = Column(String(20), nullable=False, default="Both")
    moderation_status = Column(String(20), nullable=False, default="approved")
    is_active = Column(Boolean, nullable=False, default=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "unit IN ('Kilogram', 'Gram', 'Quintal', 'Bag', 'Piece', 'Litre')",
            name="ck_listings_unit",
        ),
        CheckConstraint("price_per_unit > 0", name="ck_listings_price_positive"),
        CheckConstraint("min_order_qty > 0", name="ck_listings_min_order_positive"),
        CheckConstraint("delivery_mode IN ('Delivery', 'Pickup', 'Both')", name="ck_listings_delivery_mode"),
        CheckConstraint(
            "moderation_status IN ('pending', 'approved', 'rejected')",
            name="ck_listings_moderation_status",
        ),
        Index(
            "idx_listings_active_price",
            "is_active",
            "moderation_status",
            "price_per_unit",
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index("idx_listings_farmer", "farmer_id"),
    )

    farmer = relationship("Farmer", back_populates="listings")
    product = relationship("Product", back_populates="listings")
    images = relationship("ProductImage", back_populates="listing", cascade="all, delete-orphan")
    inventory = relationship("InventoryItem", back_populates="listing", uselist=False, cascade="all, delete-orphan")


class ProductImage(db.Model):
    __tablename__ = "product_images"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_listing_id = Column(
        Uuid(as_uuid=True), ForeignKey("product_listings.id", ondelete="CASCADE"), nullable=False
    )
    image_url = Column(Text, nullable=False)
    is_primary = Column(Boolean, nullable=False, default=False)
    sort_order = Column(SmallInteger, nullable=False, default=0)

    listing = relationship("ProductListing", back_populates="images")


# ==================== MODULE E: INVENTORY MANAGEMENT ====================


class InventoryItem(db.Model):
    __tablename__ = "inventory_items"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id = Column(
        Uuid(as_uuid=True), ForeignKey("product_listings.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    available_qty = Column(Numeric(12, 3), nullable=False, default=0)
    reserved_qty = Column(Numeric(12, 3), nullable=False, default=0)
    low_stock_threshold = Column(Numeric(12, 3), nullable=False, default=5)
    version = Column(Integer, nullable=False, default=1)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        CheckConstraint("available_qty >= 0", name="ck_inventory_available_nonneg"),
        CheckConstraint("reserved_qty >= 0", name="ck_inventory_reserved_nonneg"),
    )

    listing = relationship("ProductListing", back_populates="inventory")
    reservations = relationship("StockReservation", back_populates="inventory")


class StockReservation(db.Model):
    __tablename__ = "stock_reservations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    inventory_id = Column(Uuid(as_uuid=True), ForeignKey("inventory_items.id"), nullable=False)
    order_id = Column(Uuid(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False)
    status = Column(String(20), nullable=False, default="active")
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_reservation_qty_positive"),
        CheckConstraint(
            "status IN ('active', 'committed', 'released', 'expired')",
            name="ck_reservation_status",
        ),
        Index(
            "idx_reservations_expiry",
            "status",
            "expires_at",
            postgresql_where=text("status = 'active'"),
        ),
    )

    inventory = relationship("InventoryItem", back_populates="reservations")


class StockMovement(db.Model):
    __tablename__ = "stock_movements"

    id = Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    inventory_id = Column(Uuid(as_uuid=True), ForeignKey("inventory_items.id"), nullable=False)
    movement_type = Column(String(20), nullable=False)
    quantity_delta = Column(Numeric(12, 3), nullable=False)
    reference_type = Column(String(30), nullable=True)
    reference_id = Column(Uuid(as_uuid=True), nullable=True)
    created_by = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint(
            "movement_type IN ('initial', 'reserve', 'release', 'commit_sale', 'restock', 'adjustment')",
            name="ck_stock_movement_type",
        ),
    )


class StockAdjustment(db.Model):
    __tablename__ = "stock_adjustments"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    inventory_id = Column(Uuid(as_uuid=True), ForeignKey("inventory_items.id"), nullable=False)
    adjusted_by = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    previous_qty = Column(Numeric(12, 3), nullable=False)
    new_qty = Column(Numeric(12, 3), nullable=False)
    reason = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


# ==================== MODULE F: ORDER MANAGEMENT ====================


class Order(db.Model, TimestampMixin):
    __tablename__ = "orders"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_number = Column(String(30), unique=True, nullable=False)
    buyer_id = Column(Uuid(as_uuid=True), ForeignKey("buyers.id", ondelete="RESTRICT"), nullable=False)
    total_amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    payment_status = Column(String(20), nullable=False, default="unpaid")
    shipping_address_snapshot = Column(JSONType, nullable=False)
    notes = Column(Text, nullable=True)

    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="ck_orders_total_nonneg"),
        CheckConstraint(
            "payment_status IN ('unpaid', 'pending', 'paid', 'partially_refunded', 'refunded')",
            name="ck_orders_payment_status",
        ),
    )

    seller_orders = relationship("SellerOrder", back_populates="parent_order")


class SellerOrder(db.Model, TimestampMixin):
    __tablename__ = "seller_orders"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(Uuid(as_uuid=True), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False)
    farmer_id = Column(Uuid(as_uuid=True), ForeignKey("farmers.id", ondelete="RESTRICT"), nullable=False)
    sub_order_number = Column(String(35), unique=True, nullable=False)
    subtotal_amount = Column(Numeric(12, 2), nullable=False)
    status = Column(String(25), nullable=False, default="Pending")
    delivery_mode = Column(String(20), nullable=False, default="Delivery")

    __table_args__ = (
        CheckConstraint("subtotal_amount >= 0", name="ck_seller_orders_subtotal_nonneg"),
        CheckConstraint(
            "status IN ('Pending', 'Confirmed', 'Preparing', 'Ready for Pickup', 'Shipped', 'Delivered', 'Cancelled')",
            name="ck_seller_orders_status",
        ),
        CheckConstraint("delivery_mode IN ('Delivery', 'Pickup')", name="ck_seller_orders_delivery_mode"),
        Index("idx_seller_orders_farmer_status", "farmer_id", "status", "created_at"),
    )

    parent_order = relationship("Order", back_populates="seller_orders")
    items = relationship("OrderItem", back_populates="seller_order")


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    seller_order_id = Column(Uuid(as_uuid=True), ForeignKey("seller_orders.id", ondelete="RESTRICT"), nullable=False)
    listing_id = Column(Uuid(as_uuid=True), ForeignKey("product_listings.id", ondelete="RESTRICT"), nullable=False)
    product_name_ta_snapshot = Column(String(180), nullable=False)
    product_name_en_snapshot = Column(String(180), nullable=False)
    unit_snapshot = Column(String(20), nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False)
    unit_price_snapshot = Column(Numeric(12, 2), nullable=False)
    line_total = Column(Numeric(12, 2), nullable=False)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_items_qty_positive"),
        CheckConstraint("unit_price_snapshot >= 0", name="ck_order_items_price_nonneg"),
        CheckConstraint("line_total >= 0", name="ck_order_items_total_nonneg"),
    )

    seller_order = relationship("SellerOrder", back_populates="items")


class OrderStatusHistory(db.Model):
    __tablename__ = "order_status_history"

    id = Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    seller_order_id = Column(Uuid(as_uuid=True), ForeignKey("seller_orders.id", ondelete="CASCADE"), nullable=False)
    from_status = Column(String(25), nullable=True)
    to_status = Column(String(25), nullable=False)
    changed_by = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Delivery(db.Model):
    __tablename__ = "deliveries"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    seller_order_id = Column(
        Uuid(as_uuid=True), ForeignKey("seller_orders.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    carrier_name = Column(String(100), nullable=True)
    tracking_number = Column(String(100), nullable=True)
    estimated_delivery_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    pickup_code = Column(String(12), nullable=True)


# ==================== MODULE G: PAYMENT MANAGEMENT ====================


class Payment(db.Model, TimestampMixin):
    __tablename__ = "payments"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(Uuid(as_uuid=True), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False)
    idempotency_key = Column(String(100), unique=True, nullable=False)
    gateway = Column(String(30), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    method = Column(String(30), nullable=True)
    status = Column(String(20), nullable=False, default="created")
    gateway_order_id = Column(String(120), unique=True, nullable=True)

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payments_amount_positive"),
        CheckConstraint("method IS NULL OR method IN ('upi', 'card_tokenized', 'netbanking', 'cod')", name="ck_payments_method"),
        CheckConstraint("status IN ('created', 'authorized', 'captured', 'failed', 'refunded')", name="ck_payments_status"),
    )


class PaymentTransaction(db.Model):
    __tablename__ = "payment_transactions"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_id = Column(Uuid(as_uuid=True), ForeignKey("payments.id", ondelete="RESTRICT"), nullable=False)
    gateway_txn_id = Column(String(120), unique=True, nullable=False)
    txn_type = Column(String(20), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    status = Column(String(20), nullable=False)
    raw_safe_metadata = Column(JSONType, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (CheckConstraint("txn_type IN ('charge', 'capture', 'void')", name="ck_payment_txn_type"),)


class Refund(db.Model):
    __tablename__ = "refunds"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_id = Column(Uuid(as_uuid=True), ForeignKey("payments.id", ondelete="RESTRICT"), nullable=False)
    seller_order_id = Column(Uuid(as_uuid=True), ForeignKey("seller_orders.id"), nullable=True)
    idempotency_key = Column(String(100), unique=True, nullable=False)
    gateway_refund_id = Column(String(120), unique=True, nullable=True)
    amount = Column(Numeric(12, 2), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="initiated")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (CheckConstraint("amount > 0", name="ck_refunds_amount_positive"),)


class PaymentWebhookEvent(db.Model):
    __tablename__ = "payment_webhook_events"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    gateway = Column(String(30), nullable=False)
    event_id = Column(String(120), unique=True, nullable=False)
    event_type = Column(String(80), nullable=False)
    payment_id = Column(Uuid(as_uuid=True), ForeignKey("payments.id"), nullable=True)
    payload = Column(JSONType, nullable=False)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


# ==================== MODULE H: NOTIFICATION MANAGEMENT ====================


class Notification(db.Model):
    __tablename__ = "notifications"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(30), nullable=False)
    title_ta = Column(Text, nullable=False)
    title_en = Column(Text, nullable=False)
    message_ta = Column(Text, nullable=False)
    message_en = Column(Text, nullable=False)
    reference_type = Column(String(40), nullable=True)
    reference_id = Column(Uuid(as_uuid=True), nullable=True)
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("idx_notifications_user_unread", "user_id", "is_read", "created_at"),)


class NotificationPreference(db.Model):
    __tablename__ = "notification_preferences"

    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    in_app_enabled = Column(Boolean, nullable=False, default=True)
    sms_enabled = Column(Boolean, nullable=False, default=True)
    email_enabled = Column(Boolean, nullable=False, default=True)
    weather_alerts_enabled = Column(Boolean, nullable=False, default=True)
    order_alerts_enabled = Column(Boolean, nullable=False, default=True)


# ==================== MODULE I: AI FARMING MODULES ====================


class Crop(db.Model):
    __tablename__ = "crops"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug = Column(String(80), unique=True, nullable=False)
    name_ta = Column(String(150), nullable=False)
    name_en = Column(String(150), nullable=False)
    scientific_name = Column(String(150), nullable=True)
    typical_duration_days = Column(Integer, nullable=True)
    water_requirement_level = Column(String(20), nullable=True)


class DiseaseDetectionRecord(db.Model):
    __tablename__ = "disease_detection_records"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    farm_id = Column(Uuid(as_uuid=True), ForeignKey("farms.id", ondelete="SET NULL"), nullable=True)
    crop_id = Column(Uuid(as_uuid=True), ForeignKey("crops.id"), nullable=True)
    image_storage_key = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    predictions = relationship("AiPredictionRecord", back_populates="scan", cascade="all, delete-orphan")


class AiPredictionRecord(db.Model):
    __tablename__ = "ai_prediction_records"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scan_id = Column(
        Uuid(as_uuid=True), ForeignKey("disease_detection_records.id", ondelete="CASCADE"), nullable=False
    )
    model_name = Column(String(100), nullable=False)
    model_version = Column(String(40), nullable=False)
    is_demo = Column(Boolean, nullable=False, default=False)
    predicted_label = Column(String(180), nullable=False)
    confidence_score = Column(Numeric(5, 2), nullable=False)
    symptoms_summary = Column(Text, nullable=True)
    recommended_actions = Column(Text, nullable=True)
    raw_output = Column(JSONType, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (CheckConstraint("confidence_score >= 0 AND confidence_score <= 100", name="ck_ai_conf_range"),)

    scan = relationship("DiseaseDetectionRecord", back_populates="predictions")


class CropRecommendation(db.Model):
    __tablename__ = "crop_recommendations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    farm_id = Column(Uuid(as_uuid=True), ForeignKey("farms.id"), nullable=True)
    input_params = Column(JSONType, nullable=False)
    recommended_crops = Column(JSONType, nullable=False)
    engine_type = Column(String(30), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class IrrigationRecommendation(db.Model):
    __tablename__ = "irrigation_recommendations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farm_id = Column(Uuid(as_uuid=True), ForeignKey("farms.id"), nullable=False)
    crop_id = Column(Uuid(as_uuid=True), ForeignKey("crops.id"), nullable=True)
    sensor_connected = Column(Boolean, nullable=False, default=False)
    soil_moisture_pct = Column(Numeric(5, 2), nullable=True)
    suggested_action = Column(String(120), nullable=False)
    water_liters_estimate = Column(Numeric(10, 2), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class WeatherRecord(db.Model):
    __tablename__ = "weather_records"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    location_id = Column(Uuid(as_uuid=True), ForeignKey("farm_locations.id"), nullable=False)
    source = Column(String(60), nullable=False)
    is_demo = Column(Boolean, nullable=False, default=False)
    observed_at = Column(DateTime(timezone=True), nullable=False)
    temperature_c = Column(Numeric(5, 2), nullable=True)
    humidity_pct = Column(Numeric(5, 2), nullable=True)
    wind_speed_kmh = Column(Numeric(6, 2), nullable=True)
    rainfall_mm = Column(Numeric(6, 2), nullable=True)
    forecast_payload = Column(JSONType, nullable=True)


class ChatSession(db.Model, TimestampMixin):
    __tablename__ = "chat_sessions"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(180), nullable=True)
    language = Column(String(10), nullable=False, default="ta")

    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(db.Model):
    __tablename__ = "chat_messages"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(Uuid(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(15), nullable=False)
    content = Column(Text, nullable=False)
    model_used = Column(String(60), nullable=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (CheckConstraint("role IN ('user', 'assistant', 'system')", name="ck_chat_msg_role"),)

    session = relationship("ChatSession", back_populates="messages")


# ==================== MODULE J: MARKET INTELLIGENCE ====================


class MarketLocation(db.Model):
    __tablename__ = "market_locations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    market_name = Column(String(180), nullable=False)
    district = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False, default="Tamil Nadu")

    __table_args__ = (UniqueConstraint("market_name", "district", "state", name="uq_market_location"),)


class PriceSource(db.Model):
    __tablename__ = "price_sources"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(150), nullable=False)
    is_official_api = Column(Boolean, nullable=False, default=False)


class MarketPrice(db.Model):
    __tablename__ = "market_prices"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    crop_id = Column(Uuid(as_uuid=True), ForeignKey("crops.id"), nullable=False)
    market_location_id = Column(Uuid(as_uuid=True), ForeignKey("market_locations.id"), nullable=False)
    source_id = Column(Uuid(as_uuid=True), ForeignKey("price_sources.id"), nullable=False)
    unit = Column(String(20), nullable=False, default="Quintal")
    min_price = Column(Numeric(12, 2), nullable=False)
    max_price = Column(Numeric(12, 2), nullable=False)
    modal_price = Column(Numeric(12, 2), nullable=False)
    reported_date = Column(Date, nullable=False)

    __table_args__ = (
        UniqueConstraint("crop_id", "market_location_id", "source_id", "reported_date", name="uq_market_price_daily"),
    )


class PriceHistory(db.Model):
    __tablename__ = "price_history"

    id = Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    crop_id = Column(Uuid(as_uuid=True), ForeignKey("crops.id"), nullable=False)
    market_location_id = Column(Uuid(as_uuid=True), ForeignKey("market_locations.id"), nullable=False)
    modal_price = Column(Numeric(12, 2), nullable=False)
    recorded_date = Column(Date, nullable=False)

    __table_args__ = (Index("idx_price_hist_crop_date", "crop_id", "recorded_date"),)


# ==================== MODULE K: ADMINISTRATION ====================


class AdminActivityLog(db.Model):
    __tablename__ = "admin_activity_logs"

    id = Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    admin_user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    action = Column(String(100), nullable=False)
    target_type = Column(String(60), nullable=False)
    target_id = Column(Uuid(as_uuid=True), nullable=True)
    details = Column(JSONType, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ProductModerationRecord(db.Model):
    __tablename__ = "product_moderation_records"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id = Column(Uuid(as_uuid=True), ForeignKey("product_listings.id", ondelete="RESTRICT"), nullable=False)
    moderator_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    decision = Column(String(20), nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (CheckConstraint("decision IN ('approved', 'rejected', 'flagged')", name="ck_moderation_decision"),)


class SystemAuditLog(db.Model):
    __tablename__ = "system_audit_logs"

    id = Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    actor_user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    event_type = Column(String(80), nullable=False)
    entity_type = Column(String(60), nullable=False)
    entity_id = Column(Text, nullable=True)
    ip_address = Column(INETType, nullable=True)
    metadata_json = Column("metadata", JSONType, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
