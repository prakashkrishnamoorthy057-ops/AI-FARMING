import os
import uuid
from flask import Flask, g, request
from config import CONFIG_MAP
from errors.handlers import register_error_handlers
from extensions import cors, db, jwt, limiter, migrate
from logging_config import configure_logging
from api.v1.auth_bp import auth_bp
from api.v1.market_bp import market_bp
from api.v1.farming_bp import farming_bp
from seed import seed_database


def create_app(config_name: str | None = None) -> Flask:
    env_name = config_name or os.environ.get("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(CONFIG_MAP.get(env_name, CONFIG_MAP["development"]))

    if env_name == "production":
        insecure_defaults = {
            "SECRET_KEY": "dev-secret-change-in-production",
            "JWT_SECRET_KEY": "dev-jwt-secret-change-in-production",
            "PAYMENT_WEBHOOK_SECRET": "dev-webhook-secret",
        }
        for key, bad_val in insecure_defaults.items():
            if not app.config.get(key) or app.config.get(key) == bad_val:
                raise RuntimeError(f"Production requires a non-default {key} environment variable.")
        if not app.config.get("SQLALCHEMY_DATABASE_URI"):
            raise RuntimeError("Production requires DATABASE_URL environment variable.")

    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)

    @app.before_request
    def assign_request_id():
        g.request_id = request.headers.get("X-Request-Id", f"req_{uuid.uuid4().hex[:12]}")

    @app.after_request
    def attach_request_id(response):
        response.headers["X-Request-Id"] = getattr(g, "request_id", "")
        return response

    register_error_handlers(app)
    configure_logging(app)

    # Register versioned /api/v1 Blueprints
    for bp in (auth_bp, market_bp, farming_bp):
        app.register_blueprint(bp, url_prefix="/api/v1")

    # Direct /api/predict-disease route for FormData disease prediction
    from api.v1.farming_bp import predict_disease
    app.add_url_rule("/api/predict-disease", view_func=predict_disease, methods=["POST"])

    with app.app_context():
        db.create_all()
        if env_name != "testing":
            seed_database()

    return app
