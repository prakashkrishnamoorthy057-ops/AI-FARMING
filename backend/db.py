import os
import sqlite3
from werkzeug.security import generate_password_hash

DB_PATH = os.environ.get(
    "DATABASE_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "velaan_agri.db"),
)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('farmer', 'buyer')),
            phone TEXT DEFAULT '',
            preferred_lang TEXT NOT NULL DEFAULT 'ta' CHECK(preferred_lang IN ('ta', 'en')),
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS farm_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            farm_name TEXT NOT NULL,
            location TEXT NOT NULL,
            district TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'Tamil Nadu',
            soil_type TEXT NOT NULL DEFAULT 'Red Loam',
            soil_ph REAL NOT NULL DEFAULT 6.8,
            land_size_acres REAL NOT NULL DEFAULT 4.5,
            primary_crops TEXT NOT NULL DEFAULT 'Paddy, Tomato, Banana',
            irrigation_type TEXT NOT NULL DEFAULT 'Drip & Canal',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS product_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            name_ta TEXT NOT NULL,
            name_en TEXT NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            name_ta TEXT NOT NULL,
            name_en TEXT NOT NULL,
            description_ta TEXT DEFAULT '',
            description_en TEXT DEFAULT '',
            image_url TEXT DEFAULT '',
            quantity_available REAL NOT NULL DEFAULT 0,
            unit TEXT NOT NULL DEFAULT 'Kilogram',
            price_per_unit REAL NOT NULL,
            min_order REAL NOT NULL DEFAULT 1,
            grade TEXT NOT NULL DEFAULT 'Grade A',
            harvest_date TEXT NOT NULL DEFAULT '',
            farm_location TEXT NOT NULL DEFAULT '',
            delivery_mode TEXT NOT NULL DEFAULT 'Both',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (farmer_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES product_categories(id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            buyer_id INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN (
                'Pending', 'Confirmed', 'Preparing', 'Ready for Pickup',
                'Shipped', 'Delivered', 'Cancelled'
            )),
            delivery_address TEXT NOT NULL DEFAULT '',
            delivery_mode TEXT NOT NULL DEFAULT 'Delivery',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (buyer_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            farmer_id INTEGER NOT NULL,
            quantity REAL NOT NULL,
            unit_price REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id),
            FOREIGN KEY (farmer_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title_ta TEXT NOT NULL,
            title_en TEXT NOT NULL,
            message_ta TEXT NOT NULL,
            message_en TEXT NOT NULL,
            type TEXT NOT NULL DEFAULT 'info',
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS disease_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            crop_name TEXT NOT NULL,
            image_name TEXT NOT NULL,
            predicted_disease TEXT NOT NULL,
            confidence REAL NOT NULL,
            is_demo INTEGER NOT NULL DEFAULT 1,
            symptoms TEXT NOT NULL,
            recommendations TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            language TEXT NOT NULL DEFAULT 'ta',
            is_demo INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )

    # Seed only if categories are empty
    existing_cats = cur.execute("SELECT COUNT(*) FROM product_categories").fetchone()[0]
    if existing_cats == 0:
        categories = [
            ("vegetables", "காய்கறிகள்", "Vegetables", 1),
            ("fruits", "பழங்கள்", "Fruits", 2),
            ("nuts-dry-fruits", "கொட்டைகள் மற்றும் உலர் பழங்கள்", "Nuts & Dry Fruits", 3),
            ("rice-paddy", "அரிசி மற்றும் நெல்", "Rice & Paddy", 4),
            ("grains-millets", "தானியங்கள் மற்றும் சிறுதானியங்கள்", "Grains & Millets", 5),
            ("pulses", "பருப்பு வகைகள்", "Pulses", 6),
            ("spices", "மசாலாப் பொருட்கள்", "Spices", 7),
            ("other-products", "இதர விவசாயப் பொருட்கள்", "Other Agricultural Products", 8),
        ]
        cur.executemany(
            "INSERT INTO product_categories (slug, name_ta, name_en, sort_order) VALUES (?, ?, ?, ?)",
            categories,
        )

    existing_users = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing_users == 0:
        farmer_pw = generate_password_hash("Farmer@123")
        buyer_pw = generate_password_hash("Buyer@123")
        cur.execute(
            "INSERT INTO users (name, email, password_hash, role, phone, preferred_lang) VALUES (?, ?, ?, ?, ?, ?)",
            ("முருகன் (Murugan K)", "farmer@velaan.in", farmer_pw, "farmer", "+91 98765 43210", "ta"),
        )
        farmer1_id = cur.lastrowid

        cur.execute(
            "INSERT INTO users (name, email, password_hash, role, phone, preferred_lang) VALUES (?, ?, ?, ?, ?, ?)",
            ("செல்வி (Selvi R)", "selvi@velaan.in", farmer_pw, "farmer", "+91 98422 11223", "ta"),
        )
        farmer2_id = cur.lastrowid

        cur.execute(
            "INSERT INTO users (name, email, password_hash, role, phone, preferred_lang) VALUES (?, ?, ?, ?, ?, ?)",
            ("அருண் (Arun Kumar)", "buyer@velaan.in", buyer_pw, "buyer", "+91 99440 55667", "en"),
        )
        buyer_id = cur.lastrowid

        cur.execute(
            """INSERT INTO farm_details
            (user_id, farm_name, location, district, state, soil_type, soil_ph, land_size_acres, primary_crops, irrigation_type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                farmer1_id,
                "பசுமை வேளாண் பண்ணை (Pasumai Organic Farm)",
                "பொள்ளாச்சி (Pollachi)",
                "Coimbatore",
                "Tamil Nadu",
                "Red Loam",
                6.7,
                6.5,
                "Tomato, Ponni Rice, Coconut, Turmeric",
                "Drip Irrigation",
            ),
        )
        cur.execute(
            """INSERT INTO farm_details
            (user_id, farm_name, location, district, state, soil_type, soil_ph, land_size_acres, primary_crops, irrigation_type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                farmer2_id,
                "காவிரி டெல்டா பண்ணை (Cauvery Delta Farm)",
                "தஞ்சாவூர் (Thanjavur)",
                "Thanjavur",
                "Tamil Nadu",
                "Alluvial Clay",
                6.9,
                10.0,
                "Seeraga Samba Rice, Ragi, Banana, Toor Dal",
                "Canal + Borewell",
            ),
        )

        # Map category slugs to ids
        cat_rows = cur.execute("SELECT id, slug FROM product_categories").fetchall()
        cat_map = {r["slug"]: r["id"] for r in cat_rows}

        seed_products = [
            (
                farmer1_id,
                cat_map["vegetables"],
                "தக்காளி",
                "Tomato",
                "இயற்கை முறையில் விளைவிக்கப்பட்ட நாட்டுத் தக்காளி.",
                "Freshly harvested country tomatoes grown using natural compost.",
                "https://images.unsplash.com/photo-1592924357228-91a4daadcfea?auto=format&fit=crop&w=800&q=80",
                500,
                "Kilogram",
                30,
                5,
                "Grade A",
                "2026-12-12",
                "Pollachi, Coimbatore",
                "Both",
            ),
            (
                farmer1_id,
                cat_map["vegetables"],
                "வெங்காயம்",
                "Onion",
                "தரமான சின்ன மற்றும் பெரிய வெங்காயம் நேரடி பண்ணை விற்பனை.",
                "Farm-fresh shallots and red onions cured for long shelf life.",
                "https://images.unsplash.com/photo-1618512496248-a07fe83aa8cb?auto=format&fit=crop&w=800&q=80",
                350,
                "Kilogram",
                45,
                5,
                "Grade A",
                "2026-12-10",
                "Pollachi, Coimbatore",
                "Both",
            ),
            (
                farmer1_id,
                cat_map["vegetables"],
                "முருங்கைக்காய்",
                "Drumstick",
                "சுவையான மற்றும் சத்தான பண்ணை முருங்கைக்காய்.",
                "Tender, nutrient-rich drumsticks harvested fresh every morning.",
                "https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=800&q=80",
                120,
                "Kilogram",
                55,
                2,
                "Export Quality",
                "2026-12-13",
                "Oddanchatram, Dindigul",
                "Both",
            ),
            (
                farmer1_id,
                cat_map["fruits"],
                "மாம்பழம்",
                "Mango",
                "இனிப்பான இமாம் பசந்த் மற்றும் அல்போன்சா மாம்பழம்.",
                "Naturally ripened sweet mangoes free from artificial carbide.",
                "https://images.unsplash.com/photo-1553279768-865429fa0078?auto=format&fit=crop&w=800&q=80",
                220,
                "Kilogram",
                110,
                3,
                "Grade A+",
                "2026-12-11",
                "Krishnagiri, Tamil Nadu",
                "Both",
            ),
            (
                farmer2_id,
                cat_map["fruits"],
                "வாழைப்பழம்",
                "Banana",
                "ஏலக்கி மற்றும் பூவன் வாழைப்பழம்.",
                "Sweet Yelakki and Poovan bananas harvested directly from Cauvery belt.",
                "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?auto=format&fit=crop&w=800&q=80",
                300,
                "Kilogram",
                48,
                5,
                "Grade A",
                "2026-12-13",
                "Trichy, Tamil Nadu",
                "Both",
            ),
            (
                farmer1_id,
                cat_map["nuts-dry-fruits"],
                "முந்திரி",
                "Cashew",
                "பண்ருட்டி தரமான வறுத்த மற்றும் பச்சை முந்திரி.",
                "Whole W240 grade Panruti cashews packed hygienically.",
                "https://images.unsplash.com/photo-1599599810769-bcde5a160d32?auto=format&fit=crop&w=800&q=80",
                80,
                "Kilogram",
                760,
                1,
                "W240 Premium",
                "2026-12-01",
                "Panruti, Cuddalore",
                "Delivery",
            ),
            (
                farmer2_id,
                cat_map["rice-paddy"],
                "பொன்னி அரிசி",
                "Ponni Rice",
                "பழைய பொன்னி புழுங்கல் அரிசி - 25 கிலோ மூட்டை.",
                "Aged Cauvery Delta Ponni boiled rice, aromatic and fluffy.",
                "https://images.unsplash.com/photo-1586201375761-83865001e31c?auto=format&fit=crop&w=800&q=80",
                40,
                "Bag",
                1450,
                1,
                "Grade A",
                "2026-11-28",
                "Thanjavur, Tamil Nadu",
                "Both",
            ),
            (
                farmer2_id,
                cat_map["rice-paddy"],
                "சீரக சம்பா",
                "Seeraga Samba",
                "பாரம்பரிய நறுமணமிக்க சீரக சம்பா அரிசி.",
                "Traditional aromatic Seeraga Samba rice ideal for biriyani and festive meals.",
                "https://images.unsplash.com/photo-1536304993881-ff6e9eefa2a6?auto=format&fit=crop&w=800&q=80",
                250,
                "Kilogram",
                115,
                5,
                "Traditional Organic",
                "2026-12-02",
                "Thanjavur, Tamil Nadu",
                "Both",
            ),
            (
                farmer2_id,
                cat_map["grains-millets"],
                "கேழ்வரகு",
                "Ragi (Finger Millet)",
                "சத்து நிறைந்த நாட்டுக் கேழ்வரகு தானியம்.",
                "Calcium-rich sun-dried finger millet from rainfed farms.",
                "https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?auto=format&fit=crop&w=800&q=80",
                400,
                "Kilogram",
                52,
                5,
                "Grade A",
                "2026-12-05",
                "Dharmapuri, Tamil Nadu",
                "Both",
            ),
            (
                farmer2_id,
                cat_map["pulses"],
                "துவரம் பருப்பு",
                "Toor Dal",
                "கலப்படமில்லாத பண்ணை துவரம் பருப்பு.",
                "Unpolished farm-milled Toor Dal with high protein and rich taste.",
                "https://images.unsplash.com/photo-1585996966611-29a977997288?auto=format&fit=crop&w=800&q=80",
                180,
                "Kilogram",
                138,
                2,
                "Unpolished A",
                "2026-12-03",
                "Salem, Tamil Nadu",
                "Both",
            ),
            (
                farmer1_id,
                cat_map["spices"],
                "மஞ்சள்",
                "Turmeric (Erode)",
                "உயர் குர்குமின் கொண்ட ஈரோடு மஞ்சள் விரல் மற்றும் தூள்.",
                "GI-tagged Erode turmeric with high curcumin content.",
                "https://images.unsplash.com/photo-1615485500704-8e990f9900f7?auto=format&fit=crop&w=800&q=80",
                160,
                "Kilogram",
                185,
                1,
                "Export Grade",
                "2026-11-25",
                "Erode, Tamil Nadu",
                "Both",
            ),
            (
                farmer1_id,
                cat_map["other-products"],
                "வெல்லம்",
                "Organic Jaggery",
                "ரசாயனமற்ற நாட்டு கரும்பு வெல்லம்.",
                "Chemical-free traditional sugarcane jaggery blocks.",
                "https://images.unsplash.com/photo-1604431696980-07e518647bec?auto=format&fit=crop&w=800&q=80",
                210,
                "Kilogram",
                75,
                2,
                "Organic",
                "2026-12-09",
                "Gobichettipalayam, Erode",
                "Both",
            ),
        ]

        cur.executemany(
            """INSERT INTO products (
                farmer_id, category_id, name_ta, name_en, description_ta, description_en,
                image_url, quantity_available, unit, price_per_unit, min_order,
                grade, harvest_date, farm_location, delivery_mode
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            seed_products,
        )

        # Seed one sample order
        cur.execute(
            """INSERT INTO orders (buyer_id, total_amount, status, delivery_address, delivery_mode, notes)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (buyer_id, 450, "Confirmed", "42, RS Puram, Coimbatore - 641002", "Delivery", "Morning delivery preferred"),
        )
        sample_order_id = cur.lastrowid
        cur.execute(
            """INSERT INTO order_items (order_id, product_id, farmer_id, quantity, unit_price, subtotal)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (sample_order_id, 1, farmer1_id, 15, 30, 450),
        )

        # Seed notifications
        cur.executemany(
            """INSERT INTO notifications (user_id, title_ta, title_en, message_ta, message_en, type)
            VALUES (?, ?, ?, ?, ?, ?)""",
            [
                (
                    farmer1_id,
                    "புதிய ஆர்டர் பெறப்பட்டது",
                    "New Order Received",
                    "அருண் 15 கிலோ தக்காளி ஆர்டர் செய்துள்ளார் (₹450).",
                    "Arun placed an order for 15 kg Tomato (₹450).",
                    "order",
                ),
                (
                    farmer1_id,
                    "மழை எச்சரிக்கை",
                    "Weather Advisory",
                    "பொள்ளாச்சி பகுதியில் அடுத்த 48 மணி நேரத்தில் மிதமான மழைக்கு வாய்ப்பு.",
                    "Moderate rain expected in Pollachi over the next 48 hours.",
                    "weather",
                ),
            ],
        )

        # Seed one demo disease scan
        cur.execute(
            """INSERT INTO disease_scans
            (user_id, crop_name, image_name, predicted_disease, confidence, is_demo, symptoms, recommendations)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                farmer1_id,
                "Tomato",
                "sample_tomato_leaf.jpg",
                "Early Blight (Alternaria solani) [Demo]",
                88.5,
                1,
                "Dark brown concentric rings on older lower leaves with slight yellowing around lesions.",
                "Remove affected lower leaves, avoid overhead irrigation, and apply copper-based or neem fungicide as per local agronomy advice.",
            ),
        )

    conn.commit()
    conn.close()
