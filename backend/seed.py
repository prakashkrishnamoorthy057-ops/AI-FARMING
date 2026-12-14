from extensions import db
from models import Category, CategoryTranslation, Role


def seed_database():
    """Seed only system taxonomy (roles and agricultural categories). No fake users, products, or prices."""
    if Role.query.count() == 0:
        db.session.add_all(
            [
                Role(id=1, code="farmer", description="Agricultural producer / seller"),
                Role(id=2, code="buyer", description="Marketplace buyer"),
                Role(id=3, code="admin", description="Platform administrator"),
                Role(id=4, code="moderator", description="Catalog moderator"),
            ]
        )
        db.session.flush()

    if Category.query.count() == 0:
        cat_defs = [
            ("vegetables", "காய்கறிகள்", "Vegetables", 1),
            ("fruits", "பழங்கள்", "Fruits", 2),
            ("nuts-dry-fruits", "கொட்டைகள் மற்றும் உலர் பழங்கள்", "Nuts & Dry Fruits", 3),
            ("rice-paddy", "அரிசி மற்றும் நெல்", "Rice & Paddy", 4),
            ("grains-millets", "தானியங்கள் மற்றும் சிறுதானியங்கள்", "Grains & Millets", 5),
            ("pulses", "பருப்பு வகைகள்", "Pulses", 6),
            ("spices", "மசாலாப் பொருட்கள்", "Spices", 7),
            ("oil-seeds", "எண்ணெய் வித்துக்கள்", "Oil Seeds", 8),
            ("flowers", "மலர்கள்", "Flowers", 9),
            ("coconut-products", "தேங்காய் பொருட்கள்", "Coconut Products", 10),
            ("other-products", "இதர விவசாயப் பொருட்கள்", "Other Agricultural Products", 11),
        ]
        for slug, name_ta, name_en, order in cat_defs:
            cat = Category(slug=slug, sort_order=order)
            db.session.add(cat)
            db.session.flush()
            db.session.add_all(
                [
                    CategoryTranslation(category_id=cat.id, lang_code="ta", name=name_ta),
                    CategoryTranslation(category_id=cat.id, lang_code="en", name=name_en),
                ]
            )

    db.session.commit()
