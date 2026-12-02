# MARKETNOVA AI
# FINAL SECURITY TESTING

import io
import json

from pathlib import Path
from PIL import Image
from werkzeug.datastructures import FileStorage

from app import app
from extensions import db
from models import User

from owner_access import is_owner_account

from plan_permissions import (
    get_available_features,
    get_plan_limits
)

from services.profile_picture_service import (
    process_profile_picture,
    ProfilePictureError
)

passed = 0
failed = 0


def check(name, condition):

    global passed, failed

    if condition:
        passed += 1
        print("[PASS]", name)

    else:
        failed += 1
        print("[FAIL]", name)


print("=" * 60)
print("MARKETNOVA AI - SECURITY VERIFICATION")
print("=" * 60)


# 1. APPLICATION SECURITY

check(
    "CSRF protection enabled",
    app.config.get("WTF_CSRF_ENABLED", True)
)

check(
    "HTTP-only session cookies",
    app.config.get("SESSION_COOKIE_HTTPONLY")
)

check(
    "Debug mode disabled",
    not app.debug
)

check(
    "Secret key configured",
    bool(app.config.get("SECRET_KEY"))
)


# 2. SUBSCRIPTION PERMISSIONS

expected_features = {
    "free": 4,
    "starter": 8,
    "growth": 14,
    "scale": 18
}

for plan, expected in expected_features.items():

    check(
        f"{plan.title()} feature permissions",
        len(get_available_features(plan)) == expected
    )

free_limits = get_plan_limits("free")

check(
    "Free daily analysis limit: 12",
    free_limits["daily_analyses"] == 12
)

check(
    "Free dataset limit: 12",
    free_limits["dataset_files"] == 12
)


# 3. SINGLE OWNER CONFIGURATION

with app.app_context():

    owner_path = (
        Path(app.instance_path)
        / "owner_access.json"
    )

    owner = None

    if owner_path.is_file():

        try:

            config = json.loads(
                owner_path.read_text(encoding="utf-8")
            )

            owner = db.session.get(
                User,
                config["user_id"]
            )

            check(
                "Single authorized owner configured",
                config.get("enabled") is True
                and type(config["user_id"]) is int
                and owner is not None
                and owner.email == config.get("email")
                and owner.is_active
                and owner.email_verified
            )

        except Exception:

            check("Valid owner configuration", False)

    else:

        check("Owner configuration exists", False)

    check(
        "Owner access denied outside request",
        not is_owner_account()
    )


# 4. UNAUTHENTICATED ACCESS

client = app.test_client()

protected_pages = [
    "/dashboard",
    "/profile",
    "/usage-limits",
    "/dataset-analyzer",
    "/my-subscription",
    "/payment-history",
    "/profile/picture"
]

for route in protected_pages:

    response = client.get(
        route,
        follow_redirects=False
    )

    check(
        f"Guest access blocked: {route}",
        response.status_code in (302, 303, 401, 403)
    )


# 5. CSRF PROTECTION

protected_actions = [
    "/profile/picture/upload",
    "/profile/picture/remove",
    "/logout"
]

for route in protected_actions:

    response = client.post(route)

    check(
        f"Missing CSRF rejected: {route}",
        response.status_code == 400
    )


# 6. IMAGE SECURITY

valid_image = io.BytesIO()

Image.new(
    "RGB",
    (800, 600),
    "blue"
).save(valid_image, format="PNG")

valid_image.seek(0)

upload = FileStorage(
    stream=valid_image,
    filename="test.png"
)

try:

    result = process_profile_picture(upload)

    with Image.open(io.BytesIO(result)) as image:

        check(
            "Image resized to 512 x 512",
            image.size == (512, 512)
        )

        check(
            "Image converted to safe JPEG",
            image.format == "JPEG"
        )

except Exception:

    check("Valid image processing", False)


invalid_files = [
    ("fake.jpg", b"Invalid image content"),
    ("large.png", b"x" * (2 * 1024 * 1024 + 1)),
    ("empty.jpg", b"")
]

for filename, content in invalid_files:

    upload = FileStorage(
        stream=io.BytesIO(content),
        filename=filename
    )

    try:

        process_profile_picture(upload)

        check(
            f"Rejected invalid upload: {filename}",
            False
        )

    except ProfilePictureError:

        check(
            f"Rejected invalid upload: {filename}",
            True
        )


# FINAL RESULTS

print("=" * 60)
print("TOTAL TESTS:", passed + failed)
print("PASSED:", passed)
print("FAILED:", failed)
print("=" * 60)

if failed == 0:

    print("ALL CONFIGURED SECURITY CHECKS PASSED")

else:

    print("SECURITY REVIEW REQUIRED")

raise SystemExit(1 if failed else 0)