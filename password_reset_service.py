
from datetime import datetime, timezone, timedelta
from html import escape
from urllib.parse import urlencode

from flask import current_app
from flask_mail import Message

from extensions import db, mail
from models import User, PasswordReset

import hashlib
import secrets
import re


# ==========================================
# MARKETNOVA AI - PASSWORD RESET SERVICE
# Intelligence Beyond Data
# ==========================================

RESET_EXPIRY_MINUTES = 15

RESET_COOLDOWN_SECONDS = 60

GENERIC_MESSAGE = (
    "If an eligible account exists with this email, "
    "a password reset link will be sent."
)


# ==========================================
# CURRENT UTC TIME
# ==========================================

def current_time():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


# ==========================================
# SECURE TOKEN HASHING
# ==========================================

def hash_reset_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# ==========================================
# SEND PASSWORD RESET EMAIL
# ==========================================

def send_password_reset_email(user, token):

    try:

        base_url = current_app.config.get(
            "PASSWORD_RESET_BASE_URL",
            "http://127.0.0.1:8501"
        ).rstrip("/")

        reset_url = (
            base_url
            + "/reset-password?"
            + urlencode({"token": token})
        )

        safe_url = escape(reset_url, quote=True)

        safe_name = escape(user.first_name)

        message = Message(

            subject="MarketNova AI - Password Reset",

            recipients=[user.email]

        )

        message.body = f"""
Hello {user.first_name},

We received a request to reset your
MarketNova AI account password.

Reset your password using this link:

{reset_url}

This link expires in 15 minutes.

If you did not request a password reset,
please ignore this email.

MarketNova AI
Intelligence Beyond Data
"""

        message.html = f"""
<!DOCTYPE html>
<html>
<body style="
    background:#f1f5f9;
    padding:30px;
    font-family:Arial,sans-serif;
">

<div style="
    max-width:560px;
    margin:auto;
    background:#0f172a;
    color:#ffffff;
    padding:35px;
    border-radius:18px;
">

    <h1 style="
        color:#22d3ee;
        text-align:center;
    ">
        MarketNova AI
    </h1>

    <p style="
        text-align:center;
        color:#94a3b8;
    ">
        Intelligence Beyond Data
    </p>

    <hr style="border:1px solid #334155;">

    <h2>Password Reset Request</h2>

    <p>Hello {safe_name},</p>

    <p>
        We received a request to reset
        your account password.
    </p>

    <div style="
        text-align:center;
        margin:35px 0;
    ">

        <a href="{safe_url}"
           style="
               background:#0891b2;
               color:#ffffff;
               padding:15px 30px;
               border-radius:9px;
               text-decoration:none;
               font-weight:bold;
           ">

            Reset Password

        </a>

    </div>

    <p style="color:#fbbf24;">
        This link expires in 15 minutes
        and can only be used once.
    </p>

    <p>
        If you did not request a password reset,
        you can safely ignore this email.
    </p>

    <hr style="border:1px solid #334155;">

    <p style="
        color:#94a3b8;
        text-align:center;
        font-size:12px;
    ">
        MarketNova AI Security Team
    </p>

</div>

</body>
</html>
"""

        mail.send(message)

        return True

    except Exception:

        current_app.logger.exception(
            "Password reset email delivery failed."
        )

        return False


# ==========================================
# CREATE PASSWORD RESET REQUEST
# ==========================================

def request_password_reset(email):

    email = str(email or "").strip().lower()

    try:

        user = User.query.filter_by(
            email=email
        ).first()

        # PREVENT ACCOUNT ENUMERATION

        if (
            user is None
            or not user.is_active
            or not user.email_verified
        ):

            return True, GENERIC_MESSAGE

        latest = PasswordReset.query.filter_by(

            user_id=user.id

        ).order_by(

            PasswordReset.id.desc()

        ).first()

        # PREVENT REPEATED RESET REQUESTS

        if latest:

            elapsed = (
                current_time() - latest.created_at
            ).total_seconds()

            if elapsed < RESET_COOLDOWN_SECONDS:

                return True, GENERIC_MESSAGE

        # INVALIDATE PREVIOUS RESET TOKENS

        PasswordReset.query.filter_by(

            user_id=user.id,
            is_used=False

        ).update({

            "is_used": True

        })

        # GENERATE SECURE RANDOM TOKEN

        token = secrets.token_urlsafe(32)

        reset_record = PasswordReset(

            user_id=user.id,

            token_hash=hash_reset_token(token),

            is_used=False,

            created_at=current_time(),

            expires_at=current_time() + timedelta(
                minutes=RESET_EXPIRY_MINUTES
            )

        )

        db.session.add(reset_record)

        db.session.commit()

        # SEND RECOVERY EMAIL

        sent = send_password_reset_email(
            user,
            token
        )

        if not sent:

            reset_record.is_used = True

            db.session.commit()

        return True, GENERIC_MESSAGE

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Password reset request failed."
        )

        return True, GENERIC_MESSAGE


# ==========================================
# VALIDATE RESET TOKEN
# ==========================================

def validate_reset_token(token):

    token = str(token or "").strip()

    if not token or len(token) > 128:

        return None

    record = PasswordReset.query.filter_by(

        token_hash=hash_reset_token(token),

        is_used=False

    ).first()

    if record is None:

        return None

    if record.expires_at <= current_time():

        return None

    user = db.session.get(
        User,
        record.user_id
    )

    if (
        user is None
        or not user.is_active
        or not user.email_verified
    ):

        return None

    return record


# ==========================================
# PASSWORD STRENGTH VALIDATION
# ==========================================

def validate_new_password(password):

    password = str(password or "")

    if len(password) < 12:

        return False, (
            "Password must contain at least "
            "12 characters."
        )

    if len(password.encode("utf-8")) > 72:

        return False, "Password is too long."

    if not re.search(r"[A-Z]", password):

        return False, (
            "Include an uppercase letter."
        )

    if not re.search(r"[a-z]", password):

        return False, (
            "Include a lowercase letter."
        )

    if not re.search(r"[0-9]", password):

        return False, "Include a number."

    if not re.search(
        r"[^A-Za-z0-9\s]",
        password
    ):

        return False, (
            "Include a special character."
        )

    return True, "Password is valid."


# ==========================================
# RESET USER PASSWORD
# ==========================================

def reset_user_password(
    token,
    password,
    confirm_password
):

    if password != confirm_password:

        return False, "Passwords do not match."

    valid, message = validate_new_password(
        password
    )

    if not valid:

        return False, message

    try:

        record = validate_reset_token(token)

        if record is None:

            return False, (
                "Invalid or expired password reset link."
            )

        user = db.session.get(
            User,
            record.user_id
        )

        if user.check_password(password):

            return False, (
                "Choose a password different "
                "from your current password."
            )

        # ATOMIC ONE-TIME TOKEN CLAIM

        claimed = PasswordReset.query.filter(

            PasswordReset.id == record.id,

            PasswordReset.is_used == False,

            PasswordReset.expires_at > current_time()

        ).update({

            "is_used": True,

            "used_at": current_time()

        }, synchronize_session=False)

        if claimed != 1:

            db.session.rollback()

            return False, (
                "Invalid or expired password reset link."
            )

        # HASH AND UPDATE PASSWORD

        user.set_password(password)

        # REMOVE FAILED LOGIN LOCK

        user.failed_login_attempts = 0

        user.locked_until = None

        # INVALIDATE ALL OTHER RESET LINKS

        PasswordReset.query.filter_by(

            user_id=user.id,

            is_used=False

        ).update({

            "is_used": True

        })

        db.session.commit()

        return True, (
            "Password reset successfully. "
            "Please log in with your new password."
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Password reset operation failed."
        )

        return False, (
            "Unable to reset password. "
            "Please try again."
        )
