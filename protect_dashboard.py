
from pathlib import Path
from datetime import datetime
import shutil
import ast


# ==========================================
# MARKETNOVA AI - DASHBOARD SECURITY
# Intelligence Beyond Data
# ==========================================

path = Path("app.py")

source = path.read_text(encoding="utf-8")

tree = ast.parse(source)


# FIND EXISTING DASHBOARD FUNCTION

dashboard = next(

    (
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == "dashboard"
    ),

    None

)

if dashboard is None:

    raise SystemExit(
        "Dashboard function not found. "
        "No changes made."
    )


# PREVENT DUPLICATE SECURITY INTEGRATION

if any(

    ast.unparse(decorator) == "login_required"

    for decorator in dashboard.decorator_list

):

    raise SystemExit(
        "Dashboard protection already exists."
    )


# ==========================================
# REQUIRED SECURITY IMPORTS
# ==========================================

imports = """
from flask_login import (
    login_required,
    current_user,
    logout_user
)

from flask import make_response

"""


# ==========================================
# PROTECT EXISTING DASHBOARD
# ==========================================

lines = source.splitlines(keepends=True)

indent = " " * dashboard.col_offset

body_indent = indent + "    "


security_code = '''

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

'''


# INSERT ACCOUNT VERIFICATION

body_start = dashboard.body[0].lineno - 1

lines.insert(
    body_start,
    security_code
)


# ADD LOGIN REQUIRED DECORATOR

lines.insert(

    dashboard.lineno - 1,

    indent + "@login_required\n"

)


# ==========================================
# PREVENT PRIVATE DASHBOARD CACHING
# ==========================================

cache_protection = '''

    @app.after_request
    def protect_private_dashboard(response):

        if request.endpoint == "dashboard":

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


updated_source = imports + "".join(lines)

if updated_source.count("    return app") != 1:

    raise SystemExit(
        "Application insertion point not found."
    )

updated_source = updated_source.replace(

    "    return app",

    cache_protection + "\n    return app",

    1

)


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

backup = Path(
    f"app.py.dashboard_{timestamp}.bak"
)

shutil.copy2(
    path,
    backup
)


# SAVE UPDATED APPLICATION

path.write_text(

    updated_source,

    encoding="utf-8"

)


# ==========================================
# SUCCESS MESSAGE
# ==========================================

print("--------------------------------------")
print("MARKETNOVA AI DASHBOARD SECURITY")
print("--------------------------------------")
print("Application backup created")
print("Dashboard authentication required")
print("Email verification required")
print("Inactive account protection enabled")
print("Unauthorized access protection enabled")
print("Private dashboard cache protection added")
print("Existing dashboard features preserved")
print("Python syntax validated")
print("--------------------------------------")
print("DASHBOARD PROTECTION SUCCESSFUL")
print("--------------------------------------")
