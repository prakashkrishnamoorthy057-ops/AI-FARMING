import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy.exc import IntegrityError

from migrate_app import create_migrate_app
from models import (
    db,
    User,
    Role,
    UserRole,
    Farmer,
    Farm,
    FarmLocation,
    Buyer,
    Category,
    CategoryTranslation,
    Product,
    ProductTranslation,
    ProductListing,
    InventoryItem,
    StockReservation,
    StockMovement,
    Order,
    SellerOrder,
    OrderItem,
    Payment,
)


class Phase2SchemaTests(unittest.TestCase):
    def setUp(self):
        self.app = create_migrate_app()
        self.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_all_50_tables_registered(self):
        self.assertEqual(len(db.metadata.tables), 50)

    def test_multi_role_bilingual_order_and_inventory_flow(self):
        r_farmer = Role(id=1, code="farmer", description="Farmer")
        r_buyer = Role(id=2, code="buyer", description="Buyer")
        db.session.add_all([r_farmer, r_buyer])

        user = User(
            full_name="Murugan K",
            email="murugan@velaan.in",
            password_hash="hashed",
            preferred_lang="ta",
        )
        db.session.add(user)
        db.session.flush()

        db.session.add_all([UserRole(user_id=user.id, role_id=1), UserRole(user_id=user.id, role_id=2)])
        farmer = Farmer(user_id=user.id, kyc_status="verified")
        buyer = Buyer(user_id=user.id, buyer_type="individual")
        db.session.add_all([farmer, buyer])
        db.session.flush()

        farm = Farm(farmer_id=farmer.id, farm_name="Pasumai Farm", land_size_acres=Decimal("5.00"), irrigation_type="Drip")
        db.session.add(farm)
        db.session.flush()
        db.session.add(FarmLocation(farm_id=farm.id, village_or_town="Pollachi", district="Coimbatore"))

        cat = Category(slug="vegetables", sort_order=1)
        db.session.add(cat)
        db.session.flush()
        db.session.add_all([
            CategoryTranslation(category_id=cat.id, lang_code="ta", name="காய்கறிகள்"),
            CategoryTranslation(category_id=cat.id, lang_code="en", name="Vegetables"),
        ])

        prod = Product(category_id=cat.id)
        db.session.add(prod)
        db.session.flush()
        db.session.add_all([
            ProductTranslation(product_id=prod.id, lang_code="ta", name="தக்காளி"),
            ProductTranslation(product_id=prod.id, lang_code="en", name="Tomato"),
        ])

        listing = ProductListing(
            farmer_id=farmer.id,
            farm_id=farm.id,
            product_id=prod.id,
            unit="Kilogram",
            price_per_unit=Decimal("30.00"),
            min_order_qty=Decimal("5.000"),
        )
        db.session.add(listing)
        db.session.flush()

        inv = InventoryItem(listing_id=listing.id, available_qty=Decimal("500.000"), reserved_qty=Decimal("0.000"))
        db.session.add(inv)
        db.session.flush()

        order = Order(
            order_number="ORD-2026-0001",
            buyer_id=buyer.id,
            total_amount=Decimal("300.00"),
            shipping_address_snapshot={"city": "Coimbatore"},
        )
        db.session.add(order)
        db.session.flush()

        sub = SellerOrder(
            order_id=order.id,
            farmer_id=farmer.id,
            sub_order_number="ORD-2026-0001-S1",
            subtotal_amount=Decimal("300.00"),
            delivery_mode="Delivery",
        )
        db.session.add(sub)
        db.session.flush()

        db.session.add(
            OrderItem(
                seller_order_id=sub.id,
                listing_id=listing.id,
                product_name_ta_snapshot="தக்காளி",
                product_name_en_snapshot="Tomato",
                unit_snapshot="Kilogram",
                quantity=Decimal("10.000"),
                unit_price_snapshot=Decimal("30.00"),
                line_total=Decimal("300.00"),
            )
        )
        db.session.add(
            StockReservation(
                inventory_id=inv.id,
                order_id=order.id,
                quantity=Decimal("10.000"),
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
            )
        )
        db.session.add(
            StockMovement(
                inventory_id=inv.id,
                movement_type="reserve",
                quantity_delta=Decimal("-10.000"),
                reference_type="order",
                reference_id=order.id,
            )
        )
        db.session.add(
            Payment(
                order_id=order.id,
                idempotency_key="idem-ord-0001",
                gateway="razorpay",
                amount=Decimal("300.00"),
                method="upi",
            )
        )
        db.session.commit()

        saved_order = db.session.query(Order).filter_by(order_number="ORD-2026-0001").one()
        self.assertEqual(len(saved_order.seller_orders), 1)
        self.assertEqual(saved_order.seller_orders[0].items[0].product_name_ta_snapshot, "தக்காளி")

    def test_negative_inventory_rejected_by_check_constraint(self):
        import uuid
        with self.assertRaises(IntegrityError):
            inv = InventoryItem(
                listing_id=uuid.uuid4(),
                available_qty=Decimal("-1.000"),
            )
            db.session.add(inv)
            db.session.commit()


if __name__ == "__main__":
    unittest.main()
