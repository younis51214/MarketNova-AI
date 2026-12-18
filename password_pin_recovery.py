
from datetime import timedelta
import hashlib
import hmac
import secrets
import re

from flask import current_app
from flask_mail import Message
from markupsafe import escape

from extensions import db, mail
from models import User, PasswordReset
from password_reset_service import current_time, validate_new_password

PIN_EXPIRY = 5
GRANT_EXPIRY = 5
MAX_ATTEMPTS = 5
COOLDOWN_SECONDS = 60

GENERIC_MESSAGE = (
    "If an eligible account exists, a reset PIN will be sent. "
    "Please check your email and wait 60 seconds before requesting another PIN."
)

def _mac(*parts):
    key = current_app.config["SECRET_KEY"]
    if isinstance(key, str):
        key = key.encode("utf-8")
    payload = "\0".join(str(x) for x in parts).encode("utf-8")
    return hmac.new(key, payload, hashlib.sha256).hexdigest()

def _user(email, lock=False):
    query = User.query.filter_by(email=email)
    if lock:
        query = query.with_for_update().populate_existing()
    user = query.first()
    if not user or not user.is_active or not user.email_verified:
        return None
    return user

def _send(email, subject, body, html=None):
    try:
        mail.send(Message(
            subject=subject,
            recipients=[email],
            body=body,
            html=html
        ))
        return True
    except Exception as exc:
        current_app.logger.error(
            "Password recovery email delivery failed: %s",
            type(exc).__name__
        )
        return False

def request_pin(email, challenge):
    try:
        user = _user(email, lock=True)
        if user is None:
            return

        now = current_time()

        recent = PasswordReset.query.filter(
            PasswordReset.user_id == user.id,
            PasswordReset.created_at >= now - timedelta(hours=1)
        )

        if recent.count() >= 5:
            return

        latest = PasswordReset.query.filter_by(
            user_id=user.id
        ).order_by(PasswordReset.id.desc()).first()

        if latest and (
            now - latest.created_at
        ).total_seconds() < COOLDOWN_SECONDS:
            return

        pin = f"{secrets.randbelow(1000000):06d}"
        salt = secrets.token_hex(16)
        binding = _mac("browser", user.id, challenge)
        digest = _mac("pin", user.id, challenge, salt, pin)

        PasswordReset.query.filter_by(
            user_id=user.id,
            is_used=False
        ).update(
            {"is_used": True},
            synchronize_session=False
        )

        stored = "$".join(
            ["pin1", binding, salt, "0", digest]
        )

        record = PasswordReset(
            user_id=user.id,
            token_hash=stored,
            is_used=False,
            created_at=now,
            expires_at=now + timedelta(minutes=PIN_EXPIRY)
        )

        destination = user.email
        name = user.first_name

        db.session.add(record)
        db.session.flush()
        record_id = record.id
        db.session.commit()

        sent = _send(
            destination,
            "MarketNova AI - Password Reset PIN",
            f"Hello {name},\n\n"
            f"Your password reset PIN: {pin}\n\n"
            "This PIN expires in 5 minutes.\n"
            "Do not share it with anyone.\n"
            "Ignore this email if you did not request it.",
            f"""
            <div style="font-family:Arial;padding:30px;background:#0f172a;
                        color:white;border-radius:15px">
            <h2 style="color:#22d3ee">MarketNova AI</h2>
            <p>Hello {escape(name)},</p>
            <p>Your password reset PIN is:</p>
            <h1 style="text-align:center;letter-spacing:8px;color:#22d3ee">
                {pin}
            </h1>
            <p>This PIN expires in 5 minutes.</p>
            <p>Never share this PIN with anyone.</p>
            </div>
            """
        )

        if not sent:
            PasswordReset.query.filter_by(
                id=record_id,
                token_hash=stored
            ).update(
                {"is_used": True},
                synchronize_session=False
            )
            db.session.commit()

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error(
            "Password recovery request failed: %s",
            type(exc).__name__
        )
    finally:
        db.session.rollback()


def verify_pin(email, challenge, pin):
    if not re.fullmatch(r"[0-9]{6}", pin or ""):
        return None

    try:
        user = _user(email, lock=True)
        if user is None:
            return None

        now = current_time()

        record = PasswordReset.query.filter_by(
            user_id=user.id,
            is_used=False
        ).order_by(PasswordReset.id.desc()).first()

        if record is None or record.expires_at <= now:
            return None

        old = record.token_hash
        parts = old.split("$")

        if len(parts) != 5 or parts[0] != "pin1":
            return None

        _, binding, salt, attempts, digest = parts

        if not hmac.compare_digest(
            binding, _mac("browser", user.id, challenge)
        ):
            return None

        attempts = int(attempts)

        if attempts >= MAX_ATTEMPTS:
            return None

        next_attempt = attempts + 1

        reserved = "$".join([
            "pin1", binding, salt, str(next_attempt), digest
        ])

        # Claim an attempt before checking the submitted PIN.
        claimed = PasswordReset.query.filter(
            PasswordReset.id == record.id,
            PasswordReset.token_hash == old,
            PasswordReset.is_used == False,
            PasswordReset.expires_at > now
        ).update({
            "token_hash": reserved,
            "is_used": next_attempt >= MAX_ATTEMPTS
        }, synchronize_session=False)

        if claimed != 1:
            return None

        expected = _mac(
            "pin", user.id, challenge, salt, pin
        )

        if not hmac.compare_digest(digest, expected):
            db.session.commit()
            return None

        # Exchange the PIN for a one-time recovery authorization.
        grant = secrets.token_urlsafe(32)
        grant_hash = "grant1$" + _mac(
            "grant", user.id, challenge, grant
        )

        PasswordReset.query.filter_by(
            id=record.id,
            token_hash=reserved
        ).update({
            "token_hash": grant_hash,
            "expires_at": current_time() + timedelta(minutes=GRANT_EXPIRY),
            "is_used": False
        }, synchronize_session=False)

        db.session.commit()
        return grant

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error(
            "PIN verification failed: %s",
            type(exc).__name__
        )
        return None
    finally:
        db.session.rollback()


def _grant_record(user, challenge, grant):
    if not grant or not challenge:
        return None

    return PasswordReset.query.filter(
        PasswordReset.user_id == user.id,
        PasswordReset.token_hash == (
            "grant1$" + _mac("grant", user.id, challenge, grant)
        ),
        PasswordReset.is_used == False,
        PasswordReset.expires_at > current_time()
    ).first()


def valid_grant(email, challenge, grant):
    user = _user(email)
    return bool(user and _grant_record(user, challenge, grant))


def finish_reset(email, challenge, grant, password, confirm):
    if password != confirm:
        return None, "Passwords do not match."

    valid, message = validate_new_password(password)

    if not valid:
        return None, message

    try:
        user = _user(email, lock=True)
        record = (
            _grant_record(user, challenge, grant)
            if user else None
        )

        if record is None:
            return None, "Recovery authorization expired."

        if user.check_password(password):
            return None, "Choose a different password."

        claimed = PasswordReset.query.filter(
            PasswordReset.id == record.id,
            PasswordReset.token_hash == record.token_hash,
            PasswordReset.is_used == False,
            PasswordReset.expires_at > current_time()
        ).update({
            "is_used": True,
            "used_at": current_time()
        }, synchronize_session=False)

        if claimed != 1:
            return None, "Recovery authorization expired."

        user.set_password(password)
        user.failed_login_attempts = 0
        user.locked_until = None

        PasswordReset.query.filter_by(
            user_id=user.id,
            is_used=False
        ).update({
            "is_used": True
        }, synchronize_session=False)

        user_id = user.id
        destination = user.email

        db.session.commit()

        _send(
            destination,
            "MarketNova AI - Password Changed",
            "Your account password has been changed. "
            "If you did not authorize this change, contact support."
        )

        return user_id, "Password reset successfully."

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error(
            "Password update failed: %s",
            type(exc).__name__
        )
        return None, "Unable to reset password. Please try again."
    finally:
        db.session.rollback()
