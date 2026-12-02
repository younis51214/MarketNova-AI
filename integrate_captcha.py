
from pathlib import Path
from datetime import datetime
import shutil
import ast


# ==========================================
# MARKETNOVA AI - CAPTCHA INTEGRATION
# ==========================================

path = Path("app.py")

source = path.read_text(encoding="utf-8")

tree = ast.parse(source)


# PREVENT DUPLICATE INTEGRATION

if "def captcha_image(" in source:

    raise SystemExit(
        "CAPTCHA route already exists."
    )


# REQUIRED IMPORTS

imports = """
from flask import send_file
from captcha_service import (
    create_captcha,
    verify_captcha
)

"""


# ==========================================
# CAPTCHA IMAGE ROUTE
# ==========================================

captcha_route = '''
    # ==========================================
    # CAPTCHA SECURITY VERIFICATION
    # ==========================================

    @app.route("/captcha-image", methods=["GET"])
    @limiter.limit("30 per minute")
    def captcha_image():

        image = create_captcha()

        response = send_file(
            image,
            mimetype="image/png",
            max_age=0
        )

        response.headers["Cache-Control"] = (
            "no-store, no-cache, must-revalidate, "
            "max-age=0"
        )

        response.headers["Pragma"] = "no-cache"

        response.headers["Expires"] = "0"

        response.headers["X-Content-Type-Options"] = (
            "nosniff"
        )

        return response

'''


# FIND APPLICATION RETURN

anchor = "    return app"

if source.count(anchor) != 1:

    raise SystemExit(
        "Application return not found uniquely. "
        "No changes made."
    )


# INSERT CAPTCHA ROUTE

updated_source = source.replace(
    anchor,
    captcha_route + "\n" + anchor,
    1
)

updated_source = imports + updated_source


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
    f"app.py.captcha_{timestamp}.bak"
)

shutil.copy2(path, backup)


# SAVE UPDATED APPLICATION

path.write_text(
    updated_source,
    encoding="utf-8"
)


# SUCCESS MESSAGE

print("--------------------------------------")
print("MARKETNOVA AI CAPTCHA INTEGRATION")
print("--------------------------------------")
print("Backend backup created")
print("CAPTCHA service connected")
print("CAPTCHA image route added")
print("Browser caching disabled")
print("Rate limiting enabled")
print("Python syntax validated")
print("--------------------------------------")
print("CAPTCHA ROUTE INTEGRATION SUCCESSFUL")
print("--------------------------------------")
