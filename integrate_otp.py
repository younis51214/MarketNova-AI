
from pathlib import Path
from datetime import datetime
import ast
import shutil

# ==========================================
# MARKETNOVA AI - AUTOMATIC OTP INTEGRATION
# ==========================================

path = Path("app.py")
source = path.read_text(encoding="utf-8")

tree = ast.parse(source)

# PREVENT DUPLICATE INTEGRATION

if "def verify_email(" in source:
    raise SystemExit("OTP integration already exists.")

# FIND REGISTRATION FUNCTION

register = next(
    (
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == "register"
    ),
    None
)

if register is None:
    raise SystemExit("Registration function not found.")

# FIND SUCCESSFUL REGISTRATION REDIRECT

redirect_node = next(
    (
        node for node in ast.walk(register)
        if isinstance(node, ast.Return)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "redirect"
        and "url_for('register')" in ast.unparse(node.value)
    ),
    None
)

if redirect_node is None:
    raise SystemExit(
        "Registration redirect not found. "
        "No changes saved."
    )

lines = source.splitlines(keepends=True)

indent = " " * redirect_node.col_offset

replacement = [
    indent + "session['pending_user_id'] = user.id\n",
    indent + "sent, message = create_and_send_otp(user.id)\n",
    indent + "flash(message, 'success' if sent else 'error')\n",
    indent + "return redirect(url_for('verify_email'))\n"
]

lines[
    redirect_node.lineno - 1:
    redirect_node.end_lineno
] = replacement

source = "".join(lines)

# ==========================================
# OTP ROUTES
# ==========================================

otp_routes = '''
    # ==========================================
    # EMAIL OTP VERIFICATION
    # ==========================================

    @app.route("/verify-email", methods=["GET", "POST"])
    @limiter.limit("10 per minute", methods=["POST"])
    def verify_email():

        user_id = session.get("pending_user_id")

        if not user_id:
            return redirect(url_for("register"))

        user = db.session.get(User, user_id)

        if not user or not user.is_active:
            session.pop("pending_user_id", None)
            return redirect(url_for("register"))

        if user.email_verified:
            session.pop("pending_user_id", None)
            return redirect(url_for("login"))

        if request.method == "POST":

            otp = request.form.get("otp", "").strip()

            success, message = verify_user_otp(
                user.id,
                otp
            )

            if success:

                session.pop("pending_user_id", None)

                flash(message, "success")

                return redirect(url_for("login"))

            flash(message, "error")

            return redirect(url_for("verify_email"))

        # MASK REGISTERED EMAIL

        local, domain = user.email.rsplit("@", 1)

        masked_email = local[:1] + "***@" + domain

        # GET LATEST OTP RECORD

        record = OTPVerification.query.filter_by(
            user_id=user.id,
            purpose="email_verification"
        ).order_by(
            OTPVerification.id.desc()
        ).first()

        otp_remaining = 0
        resend_remaining = 0

        if record:

            now = datetime.now(
                timezone.utc
            ).replace(tzinfo=None)

            if (
                not record.is_used
                and record.attempts < record.max_attempts
            ):

                otp_remaining = max(
                    0,
                    ceil(
                        (record.expires_at - now)
                        .total_seconds()
                    )
                )

            resend_remaining = max(
                0,
                ceil(
                    60 - (
                        now - record.created_at
                    ).total_seconds()
                )
            )

        return render_template(
            "verify_email.html",
            masked_email=masked_email,
            otp_remaining=otp_remaining,
            resend_remaining=resend_remaining
        )


    # ==========================================
    # RESEND OTP
    # ==========================================

    @app.route("/resend-otp", methods=["POST"])
    @limiter.limit("5 per hour")
    def resend_otp():

        user_id = session.get("pending_user_id")

        if not user_id:
            return redirect(url_for("register"))

        user = db.session.get(User, user_id)

        if not user or not user.is_active:
            session.pop("pending_user_id", None)
            return redirect(url_for("register"))

        success, message = create_and_send_otp(
            user.id
        )

        flash(
            message,
            "success" if success else "error"
        )

        return redirect(url_for("verify_email"))

'''

# INSERT ROUTES BEFORE APPLICATION RETURN

anchor = "    return app"

if source.count(anchor) != 1:
    raise SystemExit(
        "Application return not found uniquely. "
        "No changes saved."
    )

source = source.replace(
    anchor,
    otp_routes + "\n" + anchor,
    1
)

# ADD REQUIRED IMPORTS

imports = '''
from flask import session
from datetime import datetime, timezone
from math import ceil
from otp_service import (
    create_and_send_otp,
    verify_user_otp
)

'''

source = imports + source

# VALIDATE PYTHON SYNTAX

compile(source, "app.py", "exec")

# CREATE BACKUP

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

backup = Path(
    f"app.py.otp_{timestamp}.bak"
)

shutil.copy2(path, backup)

# SAVE UPDATED BACKEND

path.write_text(
    source,
    encoding="utf-8"
)

print("--------------------------------------")
print("MARKETNOVA AI OTP INTEGRATION")
print("--------------------------------------")
print("Backend backup created")
print("Automatic OTP delivery connected")
print("Pending user session connected")
print("Email verification route added")
print("Resend OTP route added")
print("Masked email enabled")
print("OTP countdown connected")
print("Rate limiting added")
print("Python syntax validated")
print("--------------------------------------")
print("OTP INTEGRATION SUCCESSFUL")
print("--------------------------------------")
