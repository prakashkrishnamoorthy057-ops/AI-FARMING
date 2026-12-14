import os
import tempfile
import unittest

# Use an isolated temporary database for tests
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_PATH"] = _tmp_db.name

from app import app  # noqa: E402


class VelaanApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_health_and_categories(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["status"], "ok")

        cats = self.client.get("/api/categories").get_json()["categories"]
        self.assertEqual(len(cats), 8)

    def test_bilingual_search_returns_same_product(self):
        ta_res = self.client.get("/api/products?q=தக்காளி").get_json()["products"]
        en_res = self.client.get("/api/products?q=Tomato").get_json()["products"]
        self.assertTrue(len(ta_res) >= 1)
        self.assertEqual(ta_res[0]["id"], en_res[0]["id"])

    def test_shared_auth_product_listing_and_order_flow(self):
        # 1. Login as farmer
        farmer_login = self.client.post(
            "/api/auth/login",
            json={"email": "farmer@velaan.in", "password": "Farmer@123"},
        )
        self.assertEqual(farmer_login.status_code, 200)
        farmer_token = farmer_login.get_json()["token"]
        farmer_headers = {"Authorization": f"Bearer {farmer_token}"}

        # 2. Farmer creates a product
        create_res = self.client.post(
            "/api/products",
            headers=farmer_headers,
            json={
                "category_id": 1,
                "name_ta": "கேரட்",
                "name_en": "Carrot",
                "quantity_available": 100,
                "unit": "Kilogram",
                "price_per_unit": 50,
                "min_order": 5,
                "farm_location": "Ooty, Nilgiris",
            },
        )
        self.assertEqual(create_res.status_code, 201)
        prod = create_res.get_json()["product"]
        prod_id = prod["id"]

        # 3. Login as buyer
        buyer_login = self.client.post(
            "/api/auth/login",
            json={"email": "buyer@velaan.in", "password": "Buyer@123"},
        )
        self.assertEqual(buyer_login.status_code, 200)
        buyer_headers = {"Authorization": f"Bearer {buyer_login.get_json()['token']}"}

        # 4. Prevent order exceeding stock
        bad_order = self.client.post(
            "/api/orders",
            headers=buyer_headers,
            json={"items": [{"product_id": prod_id, "quantity": 150}]},
        )
        self.assertEqual(bad_order.status_code, 400)

        # 5. Valid order: 10 x 50 = 500
        good_order = self.client.post(
            "/api/orders",
            headers=buyer_headers,
            json={
                "items": [{"product_id": prod_id, "quantity": 10}],
                "delivery_address": "Coimbatore",
            },
        )
        self.assertEqual(good_order.status_code, 201)
        order_data = good_order.get_json()
        self.assertEqual(order_data["total_amount"], 500.0)

        # 6. Verify stock deducted to 90
        prods_after = self.client.get("/api/products?q=Carrot").get_json()["products"]
        self.assertEqual(prods_after[0]["quantity_available"], 90.0)

        # 7. Cancel order & verify stock restored to 100
        cancel_res = self.client.patch(
            f"/api/orders/{order_data['order_id']}/status",
            headers=farmer_headers,
            json={"status": "Cancelled"},
        )
        self.assertEqual(cancel_res.status_code, 200)
        prods_restored = self.client.get("/api/products?q=Carrot").get_json()["products"]
        self.assertEqual(prods_restored[0]["quantity_available"], 100.0)

    def test_ai_and_intelligence_endpoints(self):
        self.assertEqual(self.client.get("/api/dashboard/overview").status_code, 200)
        self.assertEqual(self.client.get("/api/weather?district=Coimbatore").status_code, 200)
        self.assertEqual(self.client.get("/api/irrigation").status_code, 200)
        self.assertEqual(self.client.get("/api/market-prices?crop=தக்காளி").status_code, 200)
        self.assertEqual(
            self.client.post("/api/crop-recommendation", json={"soil_type": "Red Loam", "soil_ph": 6.7}).status_code,
            200,
        )
        self.assertEqual(
            self.client.post("/api/disease-detection", json={"crop_name": "Tomato", "image_name": "leaf.jpg"}).status_code,
            200,
        )
        self.assertEqual(
            self.client.post("/api/chat", json={"message": "இன்றைய சந்தை விலை என்ன?", "language": "ta"}).status_code,
            200,
        )


if __name__ == "__main__":
    unittest.main()
