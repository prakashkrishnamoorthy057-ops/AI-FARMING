import os
from flask import Flask
from flask_migrate import Migrate
from models import db


def create_migrate_app():
    app = Flask(__name__)
    default_db = "sqlite:///" + os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "velaan_phase2.db"
    )
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", default_db)
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    Migrate(app, db)
    return app


app = create_migrate_app()
