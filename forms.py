
# ==========================================
# MARKETNOVA AI
# REGISTRATION FORM VALIDATION
# ==========================================

import re

from flask_wtf import FlaskForm

from wtforms import (
    StringField,
    PasswordField,
    BooleanField,
    SubmitField
)

from wtforms.validators import (
    DataRequired,
    Optional,
    Length,
    Email,
    EqualTo,
    ValidationError
)

from email_validator import validate_email


# ==========================================
# TEXT CLEANING
# ==========================================

def clean_text(value):
    return value.strip() if value else ""


# ==========================================
# NAME VALIDATION
# ==========================================

def validate_name(form, field):

    if not field.data:
        return

    if not all(
        char.isalpha() or char in " -'"
        for char in field.data
    ):
        raise ValidationError(
            "Please enter a valid name."
        )


# ==========================================
# PHONE NUMBER VALIDATION
# ==========================================

def validate_phone(form, field):

    if not field.data:
        return

    if not re.fullmatch(
        r"\+?[0-9]{7,15}",
        field.data
    ):
        raise ValidationError(
            "Please enter a valid phone number."
        )


# ==========================================
# PASSWORD VALIDATION
# ==========================================

def validate_password_strength(form, field):

    password = field.data or ""

    if len(password.encode("utf-8")) > 72:
        raise ValidationError(
            "Password must not exceed 72 UTF-8 bytes."
        )

    if not re.search(r"[A-Z]", password):
        raise ValidationError(
            "Include an uppercase letter."
        )

    if not re.search(r"[a-z]", password):
        raise ValidationError(
            "Include a lowercase letter."
        )

    if not re.search(r"[0-9]", password):
        raise ValidationError(
            "Include a number."
        )

    if not re.search(r"[^A-Za-z0-9\s]", password):
        raise ValidationError(
            "Include a special character."
        )


# ==========================================
# REGISTRATION FORM
# ==========================================

class RegistrationForm(FlaskForm):

    first_name = StringField(
        "First Name",
        filters=[clean_text],
        validators=[
            DataRequired(
                message="First name is required."
            ),
            Length(min=1, max=60),
            validate_name
        ]
    )

    middle_name = StringField(
        "Middle Name",
        filters=[clean_text],
        validators=[
            Optional(),
            Length(max=60),
            validate_name
        ]
    )

    last_name = StringField(
        "Last Name",
        filters=[clean_text],
        validators=[
            DataRequired(
                message="Last name is required."
            ),
            Length(min=1, max=60),
            validate_name
        ]
    )

    email = StringField(
        "Email Address",
        filters=[clean_text],
        validators=[
            DataRequired(
                message="Email address is required."
            ),
            Length(max=254),
            Email(
                message="Invalid email address."
            )
        ]
    )

    phone_number = StringField(
        "Phone Number",
        filters=[clean_text],
        validators=[
            Optional(),
            validate_phone
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=12, max=72),
            validate_password_strength
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo(
                "password",
                message="Passwords do not match."
            )
        ]
    )

    terms = BooleanField(
        "Terms and Conditions",
        validators=[
            DataRequired(
                message="Please accept the terms."
            )
        ]
    )

    submit = SubmitField("Create Account")

    def validate_email(self, field):

        try:
            result = validate_email(
                field.data,
                check_deliverability=False
            )

            field.data = result.normalized.lower()

        except ValueError:
            raise ValidationError(
                "Please enter a valid email address."
            )


# ==========================================
# END OF REGISTRATION FORM
# ==========================================



# ==========================================
# MARKETNOVA AI - SECURE LOGIN FORM
# ==========================================

class LoginForm(FlaskForm):

    email = StringField(

        "Email Address",

        filters=[clean_text],

        validators=[

            DataRequired(
                message="Email address is required."
            ),

            Length(max=254),

            Email(
                message="Please enter a valid email address."
            )

        ]

    )

    password = PasswordField(

        "Password",

        validators=[

            DataRequired(
                message="Password is required."
            ),

            Length(
                max=72,
                message="Password is too long."
            )

        ]

    )

    remember = BooleanField(

        "Remember Me",

        default=False

    )

    captcha = StringField(

        "Security Verification",

        validators=[

            DataRequired(
                message="Please enter the CAPTCHA code."
            ),

            Length(
                min=6,
                max=6,
                message="CAPTCHA must contain 6 characters."
            )

        ]

    )

    submit = SubmitField("Sign In")


    # EMAIL VALIDATION

    def validate_email(self, field):

        try:

            result = validate_email(
                field.data,
                check_deliverability=False
            )

            field.data = result.normalized.lower()

        except ValueError:

            raise ValidationError(
                "Please enter a valid email address."
            )


    # PASSWORD VALIDATION

    def validate_password(self, field):

        if len(field.data.encode("utf-8")) > 72:

            raise ValidationError(
                "Password must not exceed 72 UTF-8 bytes."
            )


    # CAPTCHA VALIDATION

    def validate_captcha(self, field):

        if not re.fullmatch(
            r"[A-Za-z0-9]{6}",
            field.data or ""
        ):

            raise ValidationError(
                "Please enter a valid CAPTCHA code."
            )

