
from pathlib import Path
import shutil
import re

# ==========================================
# MARKETNOVA AI
# REGISTRATION BACKEND REPAIR
# ==========================================

path = Path("app.py")

source = path.read_text(encoding="utf-8")

# CREATE BACKUP

backup = Path("app.py.before_repair.bak")

if not backup.exists():
    shutil.copy2(path, backup)

# ADD REQUIRED IMPORTS

imports = """
from flask import request, flash, redirect, url_for
from forms import RegistrationForm
from sqlalchemy.exc import IntegrityError

"""

if "from forms import RegistrationForm" not in source:
    source = imports + source
else:
    source = """
from flask import request, flash, redirect, url_for
from sqlalchemy.exc import IntegrityError
""" + source

# ==========================================
# NEW REGISTRATION BACKEND
# ==========================================

new_route = '''
    @app.route("/register", methods=["GET", "POST"])
    @limiter.limit("10 per minute", methods=["POST"])
    def register():

        form = RegistrationForm()

        if form.validate_on_submit():

            existing_user = User.query.filter_by(
                email=form.email.data
            ).first()

            if existing_user:

                flash(
                    "An account already exists with this email.",
                    "error"
                )

                return render_template(
                    "register.html",
                    form=form
                ), 409

            try:

                user = User(
                    first_name=form.first_name.data,
                    middle_name=form.middle_name.data or None,
                    last_name=form.last_name.data,
                    email=form.email.data,
                    phone_number=form.phone_number.data or None,
                    role="user",
                    subscription_plan="free",
                    email_verified=False,
                    account_status="active",
                    terms_accepted=True
                )

                user.set_password(
                    form.password.data
                )

                db.session.add(user)
                db.session.flush()

                subscription = Subscription(
                    user_id=user.id,
                    plan_name="free",
                    billing_cycle="monthly",
                    price=0,
                    currency="USD",
                    payment_status="not_required",
                    subscription_status="active",
                    auto_renew=False
                )

                db.session.add(subscription)

                settings = UserSettings(
                    user_id=user.id,
                    theme="dark",
                    language="en",
                    currency="USD",
                    timezone="UTC",
                    email_notifications=True,
                    marketing_notifications=False,
                    security_notifications=True,
                    weekly_reports=False
                )

                db.session.add(settings)

                db.session.commit()

            except IntegrityError:

                db.session.rollback()

                flash(
                    "Account could not be created. Email may already exist.",
                    "error"
                )

                return render_template(
                    "register.html",
                    form=form
                ), 409

            except Exception:

                db.session.rollback()

                app.logger.exception(
                    "Registration failed."
                )

                flash(
                    "Registration failed. Please try again.",
                    "error"
                )

                return render_template(
                    "register.html",
                    form=form
                ), 500

            flash(
                "Account created successfully!",
                "success"
            )

            return redirect(
                url_for("register")
            )

        if request.method == "POST":

            for errors in form.errors.values():

                for error in errors:

                    flash(error, "error")

            return render_template(
                "register.html",
                form=form
            ), 400

        return render_template(
            "register.html",
            form=form
        )

'''

# FIND OLD REGISTRATION ROUTE

pattern = (
    r'    @app\.route\("/register"\)\s*'
    r'def register\(\):\s*'
    r'return render_template\(\s*'
    r'"register\.html"\s*\)'
)

source, count = re.subn(
    pattern,
    lambda match: new_route,
    source
)

if count != 1:

    raise SystemExit(
        "Old registration route not found uniquely. "
        "No changes saved."
    )

# VALIDATE PYTHON SYNTAX

compile(source, "app.py", "exec")

# SAVE CORRECTED BACKEND

path.write_text(
    source,
    encoding="utf-8"
)

print("-------------------------------------")
print("MARKETNOVA AI BACKEND REPAIR")
print("-------------------------------------")
print("Backup created successfully")
print("RegistrationForm connected")
print("GET and POST methods enabled")
print("Database registration connected")
print("Password hashing connected")
print("Duplicate email protection added")
print("Free subscription connected")
print("Python syntax validated")
print("-------------------------------------")
print("BACKEND REPAIR SUCCESSFUL")
print("-------------------------------------")
