
from pathlib import Path
from datetime import datetime
from jinja2 import Environment

import ast
import shutil


# ==========================================
# MARKETNOVA AI - PROFILE INTEGRATION
# Intelligence Beyond Data
# ==========================================

app_path = Path("app.py")

profile_path = Path("templates/profile.html")

source = app_path.read_text(
    encoding="utf-8"
)

tree = ast.parse(source)


# ==========================================
# PREVENT DUPLICATE INTEGRATION
# ==========================================

existing_functions = {

    node.name

    for node in ast.walk(tree)

    if isinstance(node, ast.FunctionDef)

}

if (
    "profile" in existing_functions
    or "logout" in existing_functions
):

    raise SystemExit(
        "Profile or logout route already exists. "
        "No changes made."
    )


# ==========================================
# REQUIRED IMPORTS
# ==========================================

imports = """
from flask import (
    request,
    redirect,
    url_for,
    flash,
    session,
    make_response,
    render_template
)

from flask_login import (
    login_required,
    current_user,
    logout_user
)

from profile_service import (
    get_user_profile,
    update_user_profile,
    get_recent_login_activity,
    get_user_initials
)

"""


# ==========================================
# USER PROFILE AND LOGOUT ROUTES
# ==========================================

routes = '''

    # ======================================
    # USER PROFILE
    # ======================================

    @app.route(
        "/profile",
        methods=["GET", "POST"]
    )
    @login_required
    @limiter.limit(
        "10 per minute",
        methods=["POST"]
    )
    def profile():

        # VERIFY ACCOUNT SECURITY

        if (
            not current_user.is_active
            or not current_user.email_verified
        ):

            logout_user()

            session.clear()

            session["_remember"] = "clear"

            flash(
                "Please sign in with a verified account.",
                "error"
            )

            return redirect(
                url_for("login")
            )


        # CURRENT AUTHENTICATED USER

        user_id = current_user.id


        # UPDATE PROFILE INFORMATION

        if request.method == "POST":

            success, message = update_user_profile(
                user_id,
                request.form
            )

            flash(
                message,
                "success" if success else "error"
            )

            return redirect(
                url_for("profile")
            )


        # RETRIEVE DATABASE INFORMATION

        profile_data = get_user_profile(
            user_id
        )

        if profile_data is None:

            logout_user()

            session.clear()

            session["_remember"] = "clear"

            flash(
                "Your account is unavailable.",
                "error"
            )

            return redirect(
                url_for("login")
            )


        # RETRIEVE RECENT LOGIN HISTORY

        activities = get_recent_login_activity(
            user_id
        )


        # RENDER PROFESSIONAL PROFILE

        return render_template(

            "profile.html",

            profile=profile_data,

            activities=activities

        )


    # ======================================
    # SECURE LOGOUT
    # ======================================

    @app.route(
        "/logout",
        methods=["POST"]
    )
    @login_required
    def logout():

        # REMOVE AUTHENTICATION

        logout_user()


        # CLEAR SESSION DATA

        session.clear()


        # REMOVE REMEMBER ME COOKIE

        session["_remember"] = "clear"


        # LOGOUT CONFIRMATION

        flash(
            "You have been logged out successfully.",
            "success"
        )


        # RETURN TO LOGIN PAGE

        return redirect(
            url_for("login")
        )


    # ======================================
    # DYNAMIC USER TEMPLATE INFORMATION
    # ======================================

    @app.context_processor
    def inject_user_information():

        if current_user.is_authenticated:

            return {

                "account_name": current_user.full_name,

                "account_email": current_user.email,

                "account_initials": get_user_initials(
                    current_user
                ),

                "account_plan": (
                    current_user.subscription_plan
                    or "free"
                ).title()

            }

        return {

            "account_name": "Guest",

            "account_email": "",

            "account_initials": "G",

            "account_plan": "Free"

        }


    # ======================================
    # PRIVATE PAGE CACHE PROTECTION
    # ======================================

    @app.after_request
    def protect_profile_response(response):

        if request.endpoint in {

            "profile",

            "logout"

        }:

            response.headers["Cache-Control"] = (
                "no-store, no-cache, "
                "must-revalidate, private, max-age=0"
            )

            response.headers["Pragma"] = "no-cache"

            response.headers["Expires"] = "0"

            response.headers["X-Content-Type-Options"] = (
                "nosniff"
            )

        return response

'''


# ==========================================
# VERIFY APPLICATION INSERTION POINT
# ==========================================

if source.count("    return app") != 1:

    raise SystemExit(
        "Application insertion point not found. "
        "No changes made."
    )


# ==========================================
# VALIDATE PROFILE TEMPLATE
# ==========================================

profile_html = profile_path.read_text(
    encoding="utf-8"
)

if not profile_html.strip():

    raise SystemExit(
        "Profile template is empty."
    )

Environment().parse(profile_html)


# ==========================================
# INTEGRATE BACKEND ROUTES
# ==========================================

updated_source = source.replace(

    "    return app",

    routes + "\n    return app",

    1

)

updated_source = imports + updated_source


# ==========================================
# VALIDATE PYTHON SYNTAX
# ==========================================

compile(

    updated_source,

    "app.py",

    "exec"

)


# ==========================================
# CREATE SECURITY BACKUP
# ==========================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

backup_path = Path(
    f"app.py.profile_integration_{timestamp}.bak"
)

shutil.copy2(
    app_path,
    backup_path
)


# ==========================================
# SAVE UPDATED APPLICATION
# ==========================================

try:

    app_path.write_text(

        updated_source,

        encoding="utf-8"

    )

except Exception:

    shutil.copy2(
        backup_path,
        app_path
    )

    raise


# ==========================================
# SUCCESS MESSAGE
# ==========================================

print("--------------------------------------")
print("MARKETNOVA AI PROFILE INTEGRATION")
print("--------------------------------------")
print("Application backup created")
print("Profile route connected")
print("Profile authentication enabled")
print("Verified account protection enabled")
print("Database profile retrieval connected")
print("Profile update service connected")
print("Login history connected")
print("Secure POST logout connected")
print("Session clearing connected")
print("Remember Me cookie clearing connected")
print("Dynamic user information available")
print("Private page cache protection added")
print("Original dashboard design preserved")
print("Python and Jinja syntax validated")
print("--------------------------------------")
print("PROFILE INTEGRATION SUCCESSFUL")
print("--------------------------------------")
