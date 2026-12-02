# MARKETNOVA AI - CENTRAL QUALITY AUDIT

import ast
import subprocess
import shutil
import sys

from pathlib import Path

ROOT = Path(__file__).resolve().parent

passed = 0
failed = 0
warnings = 0


def check(name, condition):

    global passed, failed

    if condition:
        passed += 1
        print("[PASS]", name)

    else:
        failed += 1
        print("[FAIL]", name)


def warn(message):

    global warnings

    warnings += 1

    print("[WARNING]", message)


print("=" * 65)
print("MARKETNOVA AI - CENTRAL QUALITY AUDIT")
print("=" * 65)


# 1. Python syntax verification

print("\nPYTHON SOURCE VERIFICATION\n")

files = list(ROOT.glob("*.py"))

files += list(
    (ROOT / "services").rglob("*.py")
)

for path in sorted(set(files)):

    try:

        source = path.read_text(
            encoding="utf-8-sig"
        )

        ast.parse(source)

        check(
            str(path.relative_to(ROOT)),
            True
        )

    except Exception as error:

        check(
            str(path.relative_to(ROOT)),
            False
        )

        print(error)


# 2. JavaScript verification

print("\nJAVASCRIPT VERIFICATION\n")

node = shutil.which("node")

if node:

    for path in sorted(
        (ROOT / "static/js/modules").glob("*.js")
    ):

        result = subprocess.run(
            [node, "--check", str(path)],
            capture_output=True,
            text=True
        )

        check(
            path.name,
            result.returncode == 0
        )

        if result.returncode:
            print(result.stderr)

else:

    warn("Node.js unavailable. JavaScript tests skipped.")


# 3. Dependency verification

print("\nDEPENDENCY VERIFICATION\n")

result = subprocess.run(
    [sys.executable, "-m", "pip", "check"],
    capture_output=True,
    text=True
)

check(
    "Python package compatibility",
    result.returncode == 0
)

print(result.stdout)


# 4. Application verification

print("\nFLASK APPLICATION VERIFICATION\n")

try:

    from app import app

    check("Flask application imported", True)

except Exception as error:

    check("Flask application imported", False)

    print(error)

    sys.exit(1)


check(
    "CSRF extension",
    "csrf" in app.extensions
)

check(
    "CSRF enabled",
    app.config.get("WTF_CSRF_ENABLED") is True
)

check(
    "HTTPOnly session cookies",
    app.config.get("SESSION_COOKIE_HTTPONLY") is True
)

check(
    "Debug mode disabled",
    not app.debug
)

check(
    "Secret key configured",
    bool(app.config.get("SECRET_KEY"))
)


# 5. Template verification

print("\nTEMPLATE VERIFICATION\n")

for name in app.jinja_env.list_templates():

    try:

        app.jinja_env.get_template(name)

        check(name, True)

    except Exception as error:

        check(name, False)

        print(error)


# 6. Intelligence route verification

print("\nINTELLIGENCE ROUTE VERIFICATION\n")

expected_routes = [
    "/dashboard",
    "/intelligence-tools",
    "/marketing-analytics",
    "/marketing-advisor",
    "/predictive-intelligence",
    "/dataset-analyzer",
    "/business-health",
    "/revenue-leakage",
    "/usage-limits",
    "/my-subscription"
]

registered = {
    rule.rule
    for rule in app.url_map.iter_rules()
    if "GET" in rule.methods
}

for route in expected_routes:

    check(
        "Registered: " + route,
        route in registered
    )


# 7. Guest access protection

print("\nAUTHENTICATION VERIFICATION\n")

with app.test_client() as client:

    for route in expected_routes:

        if route not in registered:
            continue

        response = client.get(route)

        check(
            "Guest protection: " + route,
            response.status_code in (
                302, 303, 401, 403
            )
        )

    response = client.get("/")

    check(
        "Homepage available",
        response.status_code == 200
    )


# 8. Original branding and assets

print("\nASSET VERIFICATION\n")

assets = [
    "static/images/logo.svg",
    "static/images/favicon.svg",
    "static/css/style.css",
    "static/js/script.js",
    "static/js/vendor/plotly.min.js"
]

for name in assets:

    path = ROOT / name

    check(
        name,
        path.is_file()
        and path.stat().st_size > 0
    )


# 9. Intelligence engine tests

print("\nINTELLIGENCE ENGINE VERIFICATION\n")

tests = [
    "test_advisor_engine.py",
    "test_business_intelligence.py"
]

for name in tests:

    path = ROOT / name

    if not path.is_file():

        warn("Missing test: " + name)

        continue

    if path.stat().st_size == 0:

        warn("Empty test: " + name)

        continue

    result = subprocess.run(
        [sys.executable, str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True
    )

    check(
        name,
        result.returncode == 0
    )

    if result.returncode:

        print(result.stdout)

        print(result.stderr)


# 10. Final report

print("\n" + "=" * 65)

print("MARKETNOVA AI QUALITY REPORT")

print("=" * 65)

print("Passed checks :", passed)

print("Failed checks :", failed)

print("Warnings      :", warnings)

print("Total checks  :", passed + failed)

if failed:

    print("STATUS: CORRECTIONS REQUIRED")

else:

    print("STATUS: ALL EXECUTED CHECKS PASSED")

print("=" * 65)

sys.exit(1 if failed else 0)