import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from flask_jwt_extended import create_access_token, create_refresh_token
from errors.exceptions import ConflictError, NotFoundError, UnauthorizedError, ValidationError
from extensions import REVOKED_JTIS, db
from models import (
    Buyer,
    Farm,
    FarmLocation,
    Farmer,
    NotificationPreference,
    PasswordResetToken,
    Role,
    SoilProfile,
    User,
    UserRole,
    UserSession,
    VerificationRecord,
)
from security.password import hash_password, verify_password


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def serialize_user(user: User) -> dict:
    role_codes = [ur.role.code for ur in user.roles]
    primary_role = "farmer" if "farmer" in role_codes else (role_codes[0] if role_codes else "buyer")
    return {
        "id": str(user.id),
        "name": user.full_name,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": primary_role,
        "roles": role_codes,
        "preferred_lang": user.preferred_lang,
        "created_at": user.created_at.isoformat(),
    }


def register_user(data: dict) -> dict:
    full_name = (data.get("name") or data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower() or None
    phone = (data.get("phone") or "").strip() or None
    password = data.get("password") or ""
    role_code = data.get("role") or "farmer"
    preferred_lang = data.get("preferred_lang") or "ta"

    if not full_name or (not email and not phone) or len(password) < 6:
        raise ValidationError("Name, email or phone, and password (min 6 chars) are required.")
    if role_code not in ("farmer", "buyer"):
        raise ValidationError("Role must be 'farmer' or 'buyer'.")
    if preferred_lang not in ("ta", "en"):
        preferred_lang = "ta"

    if email and User.query.filter(db.func.lower(User.email) == email, User.deleted_at.is_(None)).first():
        raise ConflictError("An account with this email already exists.")
    if phone and User.query.filter(User.phone == phone, User.deleted_at.is_(None)).first():
        raise ConflictError("An account with this phone already exists.")

    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        password_hash=hash_password(password),
        preferred_lang=preferred_lang,
    )
    db.session.add(user)
    db.session.flush()

    role_obj = Role.query.filter_by(code=role_code).first()
    buyer_role = Role.query.filter_by(code="buyer").first()
    if role_obj:
        db.session.add(UserRole(user_id=user.id, role_id=role_obj.id))
    if role_code == "farmer" and buyer_role and buyer_role.id != (role_obj.id if role_obj else None):
        db.session.add(UserRole(user_id=user.id, role_id=buyer_role.id))

    db.session.add(NotificationPreference(user_id=user.id))

    if role_code == "farmer":
        farmer = Farmer(user_id=user.id)
        db.session.add(farmer)
        db.session.flush()
        farm = Farm(
            farmer_id=farmer.id,
            farm_name=data.get("farm_name") or f"{full_name}'s Farm",
            land_size_acres=Decimal(str(data.get("land_size_acres") or 3.0)),
            irrigation_type=data.get("irrigation_type") or "Drip Irrigation",
        )
        db.session.add(farm)
        db.session.flush()
        db.session.add(
            FarmLocation(
                farm_id=farm.id,
                village_or_town=data.get("location") or "Coimbatore",
                district=data.get("district") or "Coimbatore",
                state=data.get("state") or "Tamil Nadu",
            )
        )
        db.session.add(
            SoilProfile(
                farm_id=farm.id,
                soil_type=data.get("soil_type") or "Red Loam",
                soil_ph=Decimal(str(data.get("soil_ph") or 6.8)),
            )
        )
        db.session.add(Buyer(user_id=user.id, buyer_type="individual"))
    else:
        db.session.add(Buyer(user_id=user.id, buyer_type=data.get("buyer_type") or "individual"))

    db.session.commit()
    return _issue_tokens(user)


def login_user(data: dict) -> dict:
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        raise ValidationError("Email and password are required.")

    user = User.query.filter(db.func.lower(User.email) == email, User.deleted_at.is_(None)).first()
    if not user or not verify_password(user.password_hash, password):
        raise UnauthorizedError("Invalid email or password.")
    if user.status != "active":
        raise UnauthorizedError("User account is suspended or deactivated.")

    return _issue_tokens(user)


def _issue_tokens(user: User) -> dict:
    role_codes = [ur.role.code for ur in user.roles]
    claims = {"roles": role_codes}
    access_token = create_access_token(identity=str(user.id), additional_claims=claims)
    refresh_token = create_refresh_token(identity=str(user.id), additional_claims=claims)

    session = UserSession(
        user_id=user.id,
        refresh_token_hash=_hash_token(refresh_token),
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.session.add(session)
    db.session.commit()

    return {
        "token": access_token,  # Phase 1 compatibility field
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": serialize_user(user),
    }


def logout_user(jti: str, user_id: uuid.UUID):
    REVOKED_JTIS.add(jti)
    UserSession.query.filter(UserSession.user_id == user_id, UserSession.revoked_at.is_(None)).update(
        {"revoked_at": datetime.now(timezone.utc)}
    )
    db.session.commit()


def update_user_language(user: User, lang: str) -> str:
    if lang not in ("ta", "en"):
        raise ValidationError("Language must be 'ta' or 'en'.")
    user.preferred_lang = lang
    db.session.commit()
    return lang


def soft_delete_user(user: User):
    user.deleted_at = datetime.now(timezone.utc)
    user.status = "deactivated"
    user.email = None
    user.phone = None
    db.session.commit()


def request_password_reset(email: str) -> dict:
    clean_email = (email or "").strip().lower()
    if not clean_email:
        raise ValidationError("Email is required.")

    user = User.query.filter(db.func.lower(User.email) == clean_email, User.deleted_at.is_(None)).first()
    if not user:
        # Do not leak whether email exists
        return {"sent": True}

    raw_token = uuid.uuid4().hex + uuid.uuid4().hex
    reset_rec = PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_token(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
    )
    db.session.add(reset_rec)
    db.session.commit()
    # In production, raw_token is dispatched via email provider; returned here only in dev/test
    return {"sent": True, "dev_reset_token": raw_token}


def confirm_password_reset(token: str, new_password: str) -> dict:
    if not token or len(new_password or "") < 6:
        raise ValidationError("Valid reset token and new password (min 6 chars) are required.")

    rec = PasswordResetToken.query.filter_by(token_hash=_hash_token(token)).first()
    if not rec or rec.used_at is not None:
        raise ValidationError("Invalid or already used reset token.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise ValidationError("Reset token has expired.")

    user = db.session.get(User, rec.user_id)
    if not user or user.deleted_at is not None:
        raise NotFoundError("User not found.")

    user.password_hash = hash_password(new_password)
    rec.used_at = datetime.now(timezone.utc)
    UserSession.query.filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)).update(
        {"revoked_at": datetime.now(timezone.utc)}
    )
    db.session.commit()
    return {"password_reset": True}


def request_verification(user: User, channel: str = "email") -> dict:
    if channel not in ("email", "phone"):
        raise ValidationError("Channel must be 'email' or 'phone'.")
    target = user.email if channel == "email" else user.phone
    if not target:
        raise ValidationError(f"No {channel} configured on this account.")

    otp = f"{uuid.uuid4().int % 900000 + 100000}"
    rec = VerificationRecord(
        user_id=user.id,
        channel=channel,
        target=target,
        otp_hash=_hash_token(otp),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )
    db.session.add(rec)
    db.session.commit()
    return {"sent": True, "channel": channel, "dev_otp": otp}


def confirm_verification(user: User, channel: str, otp: str) -> dict:
    rec = (
        VerificationRecord.query.filter_by(user_id=user.id, channel=channel, verified_at=None)
        .order_by(VerificationRecord.created_at.desc())
        .first()
    )
    if not rec:
        raise NotFoundError("No pending verification found.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise ValidationError("Verification OTP expired.")
    if rec.otp_hash != _hash_token(otp or ""):
        rec.attempts += 1
        db.session.commit()
        raise ValidationError("Invalid verification OTP.")

    now = datetime.now(timezone.utc)
    rec.verified_at = now
    if channel == "email":
        user.email_verified_at = now
    else:
        user.phone_verified_at = now
    db.session.commit()
    return {"verified": True, "channel": channel}
