
from pathlib import Path
from datetime import datetime
from jinja2 import Environment
import shutil
import ast
import re


# ==========================================
# MARKETNOVA AI - PASSWORD RECOVERY
# Intelligence Beyond Data
# ==========================================

app_path = Path("app.py")

login_path = Path("templates/login.html")

source = app_path.read_text(encoding="utf-8")

login_html = login_path.read_text(
    encoding="utf-8"
)

tree = ast.parse(source)


# PREVENT DUPLICATE INTEGRATION

existing_functions = {
    node.name
    for node in ast.walk(tree)
    if isinstance(node, ast.FunctionDef)
}

if (
    "forgot_password" in existing_functions
    or "reset_password" in existing_functions
):

    raise SystemExit(
        "Password recovery routes already exist."
    )


# ==========================================
# REQUIRED IMPORTS
# ==========================================

imports = """
from flask import make_response
from flask_login import logout_user
from email_validator import (
    validate_email,
    EmailNotValidError
)

from password_reset_service import (
    request_password_reset,
    validate_reset_token,
    reset_user_password
)

"""


# ==========================================
# PASSWORD RECOVERY ROUTES
# ==========================================

routes = '''
    # ======================================
    # FORGOT PASSWORD
    # ======================================

    @app.route(
        "/forgot-password",
        methods=["GET", "POST"]
    )
    @limiter.limit(
        "5 per hour",
        methods=["POST"]
    )
    def forgot_password():

        if request.method == "POST":

            email = request.form.get(
                "email",
                ""
            ).strip()

            try:

                result = validate_email(
                    email,
                    check_deliverability=False
                )

                email = result.normalized.lower()

            except EmailNotValidError:

                flash(
                    "Please enter a valid email address.",
                    "error"
                )

                return redirect(
                    url_for("forgot_password")
                )

            success, message = request_password_reset(
                email
            )

            flash(
                message,
                "success" if success else "error"
            )

            return redirect(
                url_for("forgot_password")
            )

        response = make_response(
            render_template(
                "forgot_password.html"
            )
        )

        response.headers["Cache-Control"] = (
            "no-store"
        )

        return response


    # ======================================
    # RESET PASSWORD
    # ======================================

    @app.route(
        "/reset-password",
        methods=["GET", "POST"]
    )
    @limiter.limit(
        "10 per minute",
        methods=["POST"]
    )
    def reset_password():

        if request.method == "POST":

            token = request.form.get(
                "token",
                ""
            ).strip()

        else:

            token = request.args.get(
                "token",
                ""
            ).strip()

        record = validate_reset_token(token)

        if record is None:

            response = make_response(
                render_template(
                    "reset_password.html",
                    token_valid=False,
                    token=""
                ),
                400
            )

            response.headers["Cache-Control"] = (
                "no-store"
            )

            response.headers["Referrer-Policy"] = (
                "no-referrer"
            )

            return response

        if request.method == "POST":

            password = request.form.get(
                "password",
                ""
            )

            confirm_password = request.form.get(
                "confirm_password",
                ""
            )

            success, message = reset_user_password(
                token,
                password,
                confirm_password
            )

            if success:

                logout_user()

                session.clear()

                session["_remember"] = "clear"

                flash(
                    message,
                    "success"
                )

                response = redirect(
                    url_for("login")
                )

                response.headers["Cache-Control"] = (
                    "no-store"
                )

                response.headers["Referrer-Policy"] = (
                    "no-referrer"
                )

                return response

            flash(
                message,
                "error"
            )

        response = make_response(
            render_template(
                "reset_password.html",
                token_valid=True,
                token=token
            )
        )

        response.headers["Cache-Control"] = (
            "no-store"
        )

        response.headers["Referrer-Policy"] = (
            "no-referrer"
        )

        response.headers["X-Content-Type-Options"] = (
            "nosniff"
        )

        return response

'''


# ==========================================
# FIND FLASK APPLICATION INSERTION POINT
# ==========================================

if source.count("    return app") != 1:

    raise SystemExit(
        "Application insertion point not found. "
        "No changes made."
    )


updated_source = source.replace(

    "    return app",

    routes + "\n    return app",

    1

)

updated_source = imports + updated_source


# ==========================================
# ACTIVATE FORGOT PASSWORD BUTTON
# ==========================================

old_handler = (
    r'document\.getElementById\("forgotPassword"\)'
    r'\s*\.addEventListener\("click",'
    r'\s*function\s*\(\s*\)\s*\{'
    r'.*?\}\);'
)

new_handler = """
document.getElementById("forgotPassword")
    .addEventListener("click", function () {

        window.location.href =
            "{{ url_for('forgot_password') }}";

    });
"""

updated_login, replaced = re.subn(

    old_handler,

    lambda match: new_handler,

    login_html,

    flags=re.DOTALL

)

if replaced != 1:

    raise SystemExit(
        "Forgot Password handler not found uniquely. "
        "No changes made."
    )


# ==========================================
# VALIDATE ALL UPDATED FILES
# ==========================================

compile(
    updated_source,
    "app.py",
    "exec"
)

Environment().parse(updated_login)

for filename in [

    "templates/forgot_password.html",

    "templates/reset_password.html"

]:

    template = Path(filename).read_text(
        encoding="utf-8"
    )

    if not template.strip():

        raise SystemExit(
            f"Template is empty: {filename}"
        )

    Environment().parse(template)


# ==========================================
# CREATE SECURITY BACKUPS
# ==========================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

app_backup = Path(
    f"app.py.recovery_{timestamp}.bak"
)

login_backup = login_path.with_name(
    f"login.html.recovery_{timestamp}.bak"
)

shutil.copy2(
    app_path,
    app_backup
)

shutil.copy2(
    login_path,
    login_backup
)


# ==========================================
# SAVE UPDATED APPLICATION
# ==========================================

try:

    app_path.write_text(
        updated_source,
        encoding="utf-8"
    )

    login_path.write_text(
        updated_login,
        encoding="utf-8"
    )

except Exception:

    shutil.copy2(app_backup, app_path)

    shutil.copy2(login_backup, login_path)

    raise


# ==========================================
# SUCCESS MESSAGE
# ==========================================

print("--------------------------------------")
print("MARKETNOVA AI PASSWORD RECOVERY")
print("--------------------------------------")
print("Application backup created")
print("Login page backup created")
print("Forgot Password route connected")
print("Reset Password route connected")
print("Email validation connected")
print("Recovery email service connected")
print("Secure token validation connected")
print("Password update connected")
print("Request rate limiting connected")
print("CSRF protection supported")
print("Current browser logout connected")
print("Forgot Password button activated")
print("Original login design preserved")
print("Python and Jinja syntax validated")
print("--------------------------------------")
print("PASSWORD RECOVERY INTEGRATION SUCCESSFUL")
print("--------------------------------------")
