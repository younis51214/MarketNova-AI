
from flask import request, current_app

from extensions import db, bcrypt

from models import User, LoginActivity

import secrets


# ==========================================
# MARKETNOVA AI - SECURE LOGIN SERVICE
# Intelligence Beyond Data
# ==========================================


# Dummy password hash for unknown accounts

DUMMY_HASH = bcrypt.generate_password_hash(
    secrets.token_hex(32)
).decode("utf-8")


# ==========================================
# RECORD LOGIN ACTIVITY
# ==========================================

def record_login_activity(
    user,
    status,
    reason=None
):

    if user is None:
        return

    activity = LoginActivity(

        user_id=user.id,

        ip_address=(
            request.remote_addr or ""
        )[:45],

        user_agent=(
            request.headers.get(
                "User-Agent", ""
            )
        )[:500],

        login_status=status,

        failure_reason=reason

    )

    db.session.add(activity)


# ==========================================
# AUTHENTICATE REGISTERED USER
# ==========================================

def authenticate_user(email, password):

    email = str(email or "").strip().lower()

    password = str(password or "")

    invalid_message = (
        "Incorrect email or password."
    )

    if not email or not password:

        return False, None, (
            "Please enter your email and password."
        )

    if len(password.encode("utf-8")) > 72:

        return False, None, invalid_message

    try:

        # FIND REGISTERED ACCOUNT

        user = User.query.filter_by(
            email=email
        ).first()

        # UNKNOWN EMAIL ADDRESS

        if user is None:

            bcrypt.check_password_hash(
                DUMMY_HASH,
                password
            )

            return False, None, invalid_message

        # CHECK PASSWORD

        password_valid = user.check_password(
            password
        )

        # CHECK ACCOUNT STATUS

        if not user.is_active:

            record_login_activity(
                user,
                "failed",
                "Inactive account"
            )

            db.session.commit()

            return False, None, invalid_message

        # CHECK ACCOUNT LOCK

        if user.is_locked():

            record_login_activity(
                user,
                "failed",
                "Account temporarily locked"
            )

            db.session.commit()

            return False, None, (
                "Login unavailable. "
                "Please try again later."
            )

        # INCORRECT PASSWORD

        if not password_valid:

            user.register_failed_login()

            record_login_activity(
                user,
                "failed",
                "Incorrect password"
            )

            db.session.commit()

            return False, None, invalid_message

        # EMAIL VERIFICATION REQUIRED

        if not user.email_verified:

            record_login_activity(
                user,
                "failed",
                "Email not verified"
            )

            db.session.commit()

            return False, user, (
                "Please verify your email "
                "before signing in."
            )

        # VALID CREDENTIALS

        return True, user, (
            "Login successful!"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Authentication failed."
        )

        return False, None, (
            "Unable to sign in. "
            "Please try again later."
        )


# ==========================================
# RECORD SUCCESSFUL LOGIN
# ==========================================

def complete_login(user):

    try:

        user.register_successful_login()

        record_login_activity(
            user,
            "success"
        )

        db.session.commit()

        return True

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to record successful login."
        )

        return False


# ==========================================
# END OF SECURE LOGIN SERVICE
# ==========================================
 