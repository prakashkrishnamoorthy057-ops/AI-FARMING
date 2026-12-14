from flask import g, jsonify
from werkzeug.exceptions import HTTPException
from extensions import db
from errors.exceptions import AppError


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        db.session.rollback()
        payload = {
            "success": False,
            "error": {
                "code": err.code,
                "message": err.message,
                "details": err.details,
                "request_id": getattr(g, "request_id", None),
            },
        }
        return jsonify(payload), err.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return (
            jsonify(
                {
                    "success": False,
                    "error": {
                        "code": err.name.upper().replace(" ", "_"),
                        "message": err.description,
                        "request_id": getattr(g, "request_id", None),
                    },
                }
            ),
            err.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        db.session.rollback()
        app.logger.exception("Unhandled exception: %s", err)
        return (
            jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INTERNAL_SERVER_ERROR",
                        "message": "An unexpected error occurred.",
                        "request_id": getattr(g, "request_id", None),
                    },
                }
            ),
            500,
        )
