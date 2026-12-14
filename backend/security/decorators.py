import uuid
from functools import wraps
from flask import g
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request
from errors.exceptions import ForbiddenError, UnauthorizedError
from models import User


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        identity = get_jwt_identity()
        try:
            uid = uuid.UUID(str(identity))
        except Exception:
            raise UnauthorizedError("Invalid token subject.")
        user = User.query.filter(User.id == uid, User.deleted_at.is_(None)).first()
        if not user or user.status != "active":
            raise UnauthorizedError("User account is inactive or missing.")
        g.current_user = user
        g.current_roles = set(get_jwt().get("roles", []))
        return fn(*args, **kwargs)

    return wrapper


def require_roles(*allowed_roles: str):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if not (g.current_roles & set(allowed_roles)):
                raise ForbiddenError(f"Required role: {', '.join(allowed_roles)}")
            return fn(*args, **kwargs)

        return wrapper

    return decorator
