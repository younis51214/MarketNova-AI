from pathlib import Path
from app import app
from intelligence_hub_routes import TOOLS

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


print("=" * 65)
print("MARKETNOVA AI - PLATFORM QUALITY AUDIT")
print("=" * 65)


# 1. Application security configuration

print("\nAPPLICATION SECURITY\n")

check(
    "Debug mode disabled",
    not app.debug
)

check(
    "Secret key configured",
    bool(app.config.get("SECRET_KEY"))
)

check(
    "CSRF protection enabled",
    app.config.get("WTF_CSRF_ENABLED") is True
)

check(
    "CSRF extension registered",
    "csrf" in app.extensions
)

check(
    "HTTPOnly session cookies",
    app.config.get("SESSION_COOKIE_HTTPONLY") is True
)


# 2. Intelligence tool registration

print("\nINTELLIGENCE TOOLS\n")

routes = {
    rule.rule
    for rule in app.url_map.iter_rules()
    if "GET" in rule.methods
}

check(
    "18 intelligence tools configured",
    len(TOOLS) == 18
)

for tool in TOOLS:

    feature, name, category, description, plan, route, number = tool

    check(
        name,
        route is not None and route in routes
    )


# 3. Guest access protection

print("\nACCOUNT ACCESS PROTECTION\n")

with app.test_client() as client:

    for tool in TOOLS:

        route = tool[5]

        if not route or route not in routes:
            continue

        try:

            response = client.get(route)

            check(
                f"Guest protection: {route}",
                response.status_code in (
                    302, 303, 401, 403
                )
            )

        except Exception:

            check(
                f"Guest protection: {route}",
                False
            )


# 4. Required static assets

print("\nFRONTEND ASSETS\n")

assets = [

    "static/images/logo.svg",

    "static/images/favicon.svg",

    "static/css/style.css",

    "static/js/script.js",

    "static/js/vendor/plotly.min.js",

    "static/js/modules/dataset_connector.js",

    "static/css/modules/dataset_connector.css"
]

for filename in assets:

    path = Path(filename)

    check(
        filename,
        path.is_file() and path.stat().st_size > 0
    )


# 5. Template validation

print("\nTEMPLATE VALIDATION\n")

for path in sorted(
    Path("templates").rglob("*.html")
):

    name = path.relative_to(
        "templates"
    ).as_posix()

    try:

        app.jinja_env.get_template(name)

        check(name, True)

    except Exception as error:

        check(name, False)

        print(
            "Template error:",
            type(error).__name__
        )


# 6. API registration

print("\nAPI REGISTRATION\n")

api_routes = {

    rule.rule

    for rule in app.url_map.iter_rules()

    if "POST" in rule.methods
}

required_apis = [

    "/api/intelligence/analyze",

    "/api/intelligence/forecast",

    "/api/dataset-connector/inspect",

    "/api/intelligence/advisor",

    "/api/final-tools/report-pdf"
]

for route in required_apis:

    check(
        route,
        route in api_routes
    )


# 7. CSRF request protection

print("\nAPI CSRF PROTECTION\n")

with app.test_client() as client:

    for route in required_apis:

        if route not in api_routes:
            continue

        response = client.post(
            route,
            json={}
        )

        check(
            f"Missing CSRF token: {route}",
            response.status_code == 400
        )


# Final summary

total = passed + failed

percentage = (
    passed / total * 100
    if total else 0
)

print("\n" + "=" * 65)

print("MARKETNOVA AI - AUDIT RESULTS")

print("=" * 65)

print("Total checks:", total)

print("Passed:", passed)

print("Failed:", failed)

print(f"Check pass rate: {percentage:.2f}%")

if failed == 0:

    print("ALL PLATFORM AUDIT CHECKS PASSED")

else:

    print("CORRECTIONS REQUIRED")

print("=" * 65)

raise SystemExit(1 if failed else 0)