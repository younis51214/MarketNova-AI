
from flask import current_app
from extensions import db
from models import User, LoginActivity

import re


# ==========================================
# MARKETNOVA AI - USER PROFILE SERVICE
# Intelligence Beyond Data
# ==========================================


# CLEAN USER INPUT

def clean_value(value):

    return str(value or "").strip()


# ==========================================
# VALIDATE PERSONAL NAME
# ==========================================

def valid_name(value):

    if not value or len(value) > 60:

        return False

    return all(

        character.isalpha()
        or character in " -'"

        for character in value

    )


# ==========================================
# GENERATE PROFILE INITIALS
# ==========================================

def get_user_initials(user):

    first = clean_value(user.first_name)

    last = clean_value(user.last_name)

    initials = ""

    if first:

        initials += first[0].upper()

    if last:

        initials += last[0].upper()

    return initials or "U"


# ==========================================
# FORMAT DATABASE DATES
# ==========================================

def format_date(value):

    if not value:

        return "Not available"

    return value.strftime(
        "%d %B %Y"
    )


def format_datetime(value):

    if not value:

        return "Not available"

    return value.strftime(
        "%d %B %Y, %I:%M %p UTC"
    )


# ==========================================
# GET REGISTERED USER PROFILE
# ==========================================

def get_user_profile(user_id):

    user = db.session.get(
        User,
        user_id
    )

    if user is None or not user.is_active:

        return None

    return {

        "id": user.id,

        "first_name": user.first_name,

        "middle_name": user.middle_name or "",

        "last_name": user.last_name,

        "full_name": user.full_name,

        "initials": get_user_initials(user),

        "email": user.email,

        "phone_number": user.phone_number or "",

        "company_name": user.company_name or "",

        "business_type": user.business_type or "",

        "country": user.country or "",

        "role": user.role,

        "subscription_plan": (
            user.subscription_plan or "free"
        ).title(),

        "email_verified": user.email_verified,

        "account_status": user.account_status.title(),

        "member_since": format_date(
            user.created_at
        ),

        "last_login": format_datetime(
            user.last_login
        )

    }


# ==========================================
# UPDATE USER PROFILE
# ==========================================

def update_user_profile(user_id, data):

    try:

        user = db.session.get(
            User,
            user_id
        )

        if (
            user is None
            or not user.is_active
            or not user.email_verified
        ):

            return False, "Account is unavailable."


        # PERSONAL INFORMATION

        first_name = clean_value(
            data.get("first_name")
        )

        middle_name = clean_value(
            data.get("middle_name")
        )

        last_name = clean_value(
            data.get("last_name")
        )

        phone_number = clean_value(
            data.get("phone_number")
        )

        company_name = clean_value(
            data.get("company_name")
        )

        business_type = clean_value(
            data.get("business_type")
        )

        country = clean_value(
            data.get("country")
        )


        # VALIDATE FIRST NAME

        if not valid_name(first_name):

            return False, (
                "Please enter a valid first name."
            )


        # VALIDATE MIDDLE NAME

        if middle_name and not valid_name(
            middle_name
        ):

            return False, (
                "Please enter a valid middle name."
            )


        # VALIDATE LAST NAME

        if not valid_name(last_name):

            return False, (
                "Please enter a valid last name."
            )


        # VALIDATE PHONE NUMBER

        if phone_number and not re.fullmatch(

            r"\+?[0-9]{7,15}",

            phone_number

        ):

            return False, (
                "Please enter a valid phone number."
            )


        # VALIDATE BUSINESS INFORMATION

        fields = {

            "Company name": company_name,

            "Business type": business_type,

            "Country": country

        }

        for label, value in fields.items():

            if len(value) > 100:

                return False, (
                    f"{label} must not exceed "
                    "100 characters."
                )


        # UPDATE ALLOWED PROFILE FIELDS

        user.first_name = first_name

        user.middle_name = middle_name or None

        user.last_name = last_name

        user.phone_number = phone_number or None

        user.company_name = company_name or None

        user.business_type = business_type or None

        user.country = country or None


        # SAVE DATABASE CHANGES

        db.session.commit()

        return True, (
            "Your profile has been updated successfully."
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "User profile update failed."
        )

        return False, (
            "Unable to update your profile. "
            "Please try again."
        )


# ==========================================
# RECENT LOGIN ACTIVITY
# ==========================================

def get_recent_login_activity(user_id):

    records = LoginActivity.query.filter_by(

        user_id=user_id

    ).order_by(

        LoginActivity.created_at.desc()

    ).limit(10).all()

    activities = []

    for record in records:

        activities.append({

            "status": record.login_status.title(),

            "ip_address": (
                record.ip_address or "Unknown"
            ),

            "device": (
                record.device_type or "Unknown"
            ),

            "browser": (
                record.browser or "Unknown"
            ),

            "operating_system": (
                record.operating_system or "Unknown"
            ),

            "date": format_datetime(
                record.created_at
            )

        })

    return activities
