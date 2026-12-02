
from app import app
from extensions import db
from models import User

from sqlalchemy import inspect

import os


# ==========================================
# MARKETNOVA AI - SECURITY TESTING
# Intelligence Beyond Data
# ==========================================

passed = 0
failed = 0


def check(name, condition):

    global passed, failed

    if condition:

        passed += 1
        print(f"[PASS] {name}")

    else:

        failed += 1
        print(f"[FAIL] {name}")


print("=" * 55)
print("MARKETNOVA AI - AUTOMATED SECURITY TEST")
print("=" * 55)


# ==========================================
# PUBLIC WEBSITE TESTING
# ==========================================

print("\n1. PUBLIC WEBSITE PAGES")

client = app.test_client()

public_pages = {

    "Home": "/",

    "Features": "/features",

    "Solutions": "/solutions",

    "Pricing": "/pricing",

    "Resources": "/resources",

    "Contact": "/contact",

    "Registration": "/register",

    "Login": "/login",

    "Forgot Password": "/forgot-password"

}

for name, route in public_pages.items():

    response = client.get(route)

    check(
        name,
        response.status_code == 200
    )


# ==========================================
# AUTHENTICATION SECURITY
# ==========================================

print("\n2. AUTHENTICATION SECURITY")

for route in ["/dashboard", "/profile"]:

    response = client.get(route)

    check(

        f"Protected route: {route}",

        response.status_code == 302
        and "/login" in (response.location or "")

    )


# ==========================================
# CAPTCHA SECURITY
# ==========================================

print("\n3. CAPTCHA SECURITY")

response = client.get("/captcha-image")

check(

    "CAPTCHA image generation",

    response.status_code == 200
    and response.mimetype == "image/png"

)

check(

    "CAPTCHA cache protection",

    "no-store" in response.headers.get(
        "Cache-Control", ""
    )

)


# ==========================================
# PASSWORD RECOVERY SECURITY
# ==========================================

print("\n4. PASSWORD RECOVERY SECURITY")

response = client.get("/reset-password")

check(

    "Missing recovery token rejected",

    response.status_code == 400

)

response = client.get(
    "/reset-password?token=invalid-test-token"
)

check(

    "Invalid recovery token rejected",

    response.status_code == 400

)

check(

    "Recovery page cache protection",

    "no-store" in response.headers.get(
        "Cache-Control", ""
    )

)


# ==========================================
# CSRF SECURITY
# ==========================================

print("\n5. CSRF AND LOGOUT SECURITY")

for route in [

    "/register",

    "/login",

    "/forgot-password",

    "/reset-password",

    "/profile",

    "/logout"

]:

    response = client.post(route, data={})

    check(

        f"Missing CSRF token rejected: {route}",

        response.status_code == 400

    )


response = client.get("/logout")

check(

    "GET logout rejected",

    response.status_code == 405

)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

print("\n6. APPLICATION SECURITY CONFIGURATION")

check(

    "Secret key configured",

    bool(app.config.get("SECRET_KEY"))
    and len(app.config["SECRET_KEY"]) >= 32

)

check(

    "CSRF protection enabled",

    app.config.get("WTF_CSRF_ENABLED") is True

)

check(

    "Session HTTPOnly enabled",

    app.config.get("SESSION_COOKIE_HTTPONLY") is True

)

check(

    "Remember Me HTTPOnly enabled",

    app.config.get("REMEMBER_COOKIE_HTTPONLY") is True

)

check(

    "Session SameSite protection",

    app.config.get("SESSION_COOKIE_SAMESITE")
    in ["Lax", "Strict"]

)

check(

    "Remember Me SameSite protection",

    app.config.get("REMEMBER_COOKIE_SAMESITE")
    in ["Lax", "Strict"]

)

check(

    "Debug mode disabled",

    not app.debug

)

check(

    "Environment file exists",

    os.path.isfile(".env")

)

check(

    "Gitignore file exists",

    os.path.isfile(".gitignore")

)


# ==========================================
# DATABASE SECURITY
# ==========================================

print("\n7. DATABASE STRUCTURE")

with app.app_context():

    tables = inspect(db.engine).get_table_names()

    required_tables = [

        "users",

        "otp_verifications",

        "password_resets",

        "login_activities",

        "subscriptions",

        "user_settings"

    ]

    for table in required_tables:

        check(
            f"Database table: {table}",
            table in tables
        )


    # TEST PASSWORD HASHING WITHOUT SAVING USER

    test_user = User(
        id=999999,
        first_name="Security",
        last_name="Test",
        email="security-test@example.com"
    )

    password = "MarketNova@Test123"

    test_user.set_password(password)

    check(

        "Password stored as hash",

        test_user.password_hash != password

    )

    check(

        "Correct password accepted",

        test_user.check_password(password)

    )

    check(

        "Incorrect password rejected",

        not test_user.check_password("WrongPassword")

    )


    # TEST PASSWORD-BOUND SESSION IDENTITY

    old_identity = test_user.get_id()

    test_user.set_password(
        "MarketNova@NewPassword456"
    )

    new_identity = test_user.get_id()

    check(

        "Password change invalidates old identity",

        old_identity != new_identity

    )


# ==========================================
# FINAL TEST REPORT
# ==========================================

total = passed + failed

percentage = (
    passed / total * 100
    if total else 0
)

print("\n" + "=" * 55)
print("FINAL SECURITY TEST REPORT")
print("=" * 55)

print("Total Tests:", total)
print("Passed Tests:", passed)
print("Failed Tests:", failed)
print(f"Test Pass Rate: {percentage:.2f}%")

if failed == 0:

    print("ALL IMPLEMENTED CHECKS PASSED")

else:

    print("SOME CHECKS REQUIRE ATTENTION")

print("=" * 55)

raise SystemExit(0 if failed == 0 else 1)
