
from pathlib import Path
from datetime import datetime
import shutil
import ast


# ==========================================
# MARKETNOVA AI - LOGIN FORM INTEGRATION
# Intelligence Beyond Data
# ==========================================

path = Path("forms.py")

source = path.read_text(encoding="utf-8")

tree = ast.parse(source)


# PREVENT DUPLICATE INTEGRATION

if any(
    isinstance(node, ast.ClassDef)
    and node.name == "LoginForm"
    for node in tree.body
):

    raise SystemExit(
        "Login form already exists."
    )


# ==========================================
# PROFESSIONAL LOGIN FORM
# ==========================================

login_form = '''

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

'''


# ==========================================
# PRESERVE EXISTING REGISTRATION FORM
# ==========================================

updated_source = source.rstrip() + "\n\n" + login_form


# VALIDATE PYTHON SYNTAX

compile(
    updated_source,
    "forms.py",
    "exec"
)


# CREATE BACKUP

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

backup = Path(
    f"forms.py.login_{timestamp}.bak"
)

shutil.copy2(path, backup)


# SAVE UPDATED FORMS

path.write_text(
    updated_source,
    encoding="utf-8"
)


# ==========================================
# SUCCESS MESSAGE
# ==========================================

print("--------------------------------------")
print("MARKETNOVA AI LOGIN FORM")
print("--------------------------------------")
print("Forms backup created")
print("Email validation added")
print("Password validation added")
print("Remember Me field added")
print("CAPTCHA field added")
print("CSRF form protection supported")
print("Registration form preserved")
print("Python syntax validated")
print("--------------------------------------")
print("LOGIN FORM INTEGRATION SUCCESSFUL")
print("--------------------------------------")
