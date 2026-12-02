
from datetime import datetime, timezone
from flask import current_app
from extensions import db
from models import User, OTPVerification
from email_service import send_verification_email


# ==========================================
# MARKETNOVA AI
# SECURE OTP SERVICE
# ==========================================

def current_time():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


# ==========================================
# GENERATE AND SEND OTP
# ==========================================

def create_and_send_otp(user_id):

    user = db.session.get(User, user_id)

    if not user:

        return False, "User account not found."

    if user.email_verified:

        return False, "Email is already verified."

    try:

        latest = OTPVerification.query.filter_by(
            user_id=user.id,
            purpose="email_verification"
        ).order_by(
            OTPVerification.id.desc()
        ).first()

        # RESEND COOLDOWN

        if latest:

            elapsed = (
                current_time() - latest.created_at
            ).total_seconds()

            if elapsed < 60:

                remaining = max(
                    1, int(60 - elapsed)
                )

                return False, (
                    f"Please wait {remaining} seconds "
                    "before requesting another OTP."
                )

        # INVALIDATE PREVIOUS OTP CODES

        OTPVerification.query.filter_by(
            user_id=user.id,
            purpose="email_verification",
            is_used=False
        ).update({
            "is_used": True
        })

        # GENERATE RANDOM SIX-DIGIT OTP

        otp = OTPVerification.generate_otp()

        record = OTPVerification(
            user_id=user.id,
            purpose="email_verification",
            delivery_method="email",
            max_attempts=current_app.config.get(
                "OTP_MAX_ATTEMPTS", 5
            )
        )

        record.set_otp(otp)

        db.session.add(record)

        db.session.commit()

        # SEND OTP EMAIL

        sent = send_verification_email(
            user.email,
            user.full_name,
            otp
        )

        if not sent:

            record.is_used = True

            db.session.commit()

            return False, (
                "Unable to send OTP. "
                "Please try again later."
            )

        return True, (
            "Verification code sent successfully."
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "OTP generation failed."
        )

        return False, (
            "Unable to generate verification code."
        )


# ==========================================
# VERIFY OTP
# ==========================================

def verify_user_otp(user_id, otp):

    user = db.session.get(User, user_id)

    if not user:

        return False, "User account not found."

    if user.email_verified:

        return True, "Email is already verified."

    otp = str(otp).strip()

    if len(otp) != 6 or not otp.isascii() or not otp.isdigit():

        return False, (
            "Please enter a valid six-digit OTP."
        )

    record = OTPVerification.query.filter_by(
        user_id=user.id,
        purpose="email_verification",
        is_used=False
    ).order_by(
        OTPVerification.id.desc()
    ).first()

    if not record:

        return False, (
            "No active OTP found. Request a new code."
        )

    if record.is_expired():

        return False, (
            "OTP has expired. Request a new code."
        )

    if record.attempts >= record.max_attempts:

        return False, (
            "Maximum attempts reached. "
            "Request a new OTP."
        )

    try:

        valid = record.verify_otp(otp)

        if not valid:

            db.session.commit()

            remaining = max(
                0,
                record.max_attempts - record.attempts
            )

            return False, (
                f"Incorrect OTP. "
                f"{remaining} attempts remaining."
            )

        user.email_verified = True

        db.session.commit()

        return True, (
            "Email verified successfully!"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "OTP verification failed."
        )

        return False, (
            "Verification failed. Please try again."
        )
