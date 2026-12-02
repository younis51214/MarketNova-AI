
from pathlib import Path
from datetime import datetime
import shutil
import ast


# ==========================================
# MARKETNOVA AI - SECURE LOGIN INTEGRATION
# Intelligence Beyond Data
# ==========================================

path = Path("app.py")

source = path.read_text(encoding="utf-8")

tree = ast.parse(source)


# FIND EXISTING LOGIN FUNCTION

login = next(
    (
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == "login"
    ),
    None
)

if login is None:

    raise SystemExit(
        "Login function not found. No changes made."
    )


# PREVENT DUPLICATE INTEGRATION

if "authenticate_user(" in ast.unparse(login):

    raise SystemExit(
        "Secure login already integrated."
    )


# ==========================================
# REQUIRED IMPORTS
# ==========================================

imports = """
from flask_login import login_user, current_user

from forms import LoginForm

from login_service import (
    authenticate_user,
    complete_login
)

"""


# ==========================================
# PROFESSIONAL SECURE LOGIN ROUTE
# ==========================================

login_route = '''
    @app.route("/login", methods=["GET", "POST"])
    @limiter.limit("10 per minute", methods=["POST"])
    def login():

        if current_user.is_authenticated:

            return redirect(url_for("dashboard"))

        form = LoginForm()

        if request.method == "POST":

            # MANDATORY CAPTCHA VERIFICATION

            captcha_valid, captcha_message = verify_captcha(
                request.form.get("captcha", "")
            )

            if not captcha_valid:

                flash(captcha_message, "error")

                return render_template(
                    "login.html",
                    form=form
                ), 400

            # VALIDATE LOGIN FORM

            if not form.validate_on_submit():

                for errors in form.errors.values():

                    for error in errors:

                        flash(error, "error")

                return render_template(
                    "login.html",
                    form=form
                ), 400

            # AUTHENTICATE USER

            success, user, message = authenticate_user(
                form.email.data,
                form.password.data
            )

            if not success:

                # RECOVER UNVERIFIED ACCOUNTS
                # ONLY AFTER CORRECT PASSWORD

                if (
                    user is not None
                    and not user.email_verified
                    and user.is_active
                ):

                    session.clear()

                    session["pending_user_id"] = user.id

                    sent, otp_message = create_and_send_otp(
                        user.id
                    )

                    flash(
                        otp_message,
                        "success" if sent else "error"
                    )

                    return redirect(
                        url_for("verify_email")
                    )

                flash(message, "error")

                return render_template(
                    "login.html",
                    form=form
                ), 401

            # RECORD SUCCESSFUL LOGIN

            if not complete_login(user):

                flash(
                    "Unable to complete login. Please try again.",
                    "error"
                )

                return render_template(
                    "login.html",
                    form=form
                ), 500

            # CREATE SECURE USER SESSION

            session.clear()

            logged_in = login_user(
                user,
                remember=form.remember.data,
                fresh=True
            )

            if not logged_in:

                flash(
                    "Unable to sign in.",
                    "error"
                )

                return redirect(url_for("login"))

            session.permanent = True

            flash(
                "Welcome back, " + user.first_name + "!",
                "success"
            )

            return redirect(
                url_for("dashboard")
            )

        return render_template(
            "login.html",
            form=form
        )

'''


# ==========================================
# REPLACE OLD LOGIN ROUTE AUTOMATICALLY
# ==========================================

lines = source.splitlines(keepends=True)

start_line = min(
    [login.lineno] +
    [
        decorator.lineno
        for decorator in login.decorator_list
    ]
)

end_line = login.end_lineno

lines[
    start_line - 1:end_line
] = [login_route + "\n"]

updated_source = imports + "".join(lines)


# VALIDATE PYTHON SYNTAX

compile(
    updated_source,
    "app.py",
    "exec"
)


# CREATE BACKUP

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

backup = Path(
    f"app.py.login_{timestamp}.bak"
)

shutil.copy2(path, backup)


# SAVE UPDATED BACKEND

path.write_text(
    updated_source,
    encoding="utf-8"
)


# ==========================================
# SUCCESS MESSAGE
# ==========================================

print("--------------------------------------")
print("MARKETNOVA AI SECURE LOGIN")
print("--------------------------------------")
print("Backend backup created")
print("Login GET and POST routes connected")
print("Database authentication connected")
print("Password verification connected")
print("Mandatory CAPTCHA validation connected")
print("Email verification protection connected")
print("Unverified account recovery connected")
print("Login activity recording connected")
print("Remember Me functionality connected")
print("User session creation connected")
print("Dashboard redirection connected")
print("Login rate limiting enabled")
print("Python syntax validated")
print("--------------------------------------")
print("SECURE LOGIN INTEGRATION SUCCESSFUL")
print("--------------------------------------")
