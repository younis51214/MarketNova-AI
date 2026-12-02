from pathlib import Path
from app import app
from sqlalchemy.engine import make_url


def production_audit():

    results = []

    def check(name, passed):

        results.append(bool(passed))

        status = "PASS" if passed else "REVIEW"

        print(f"[{status}] {name}")

    print("=" * 65)
    print("MARKETNOVA AI")
    print("PRODUCTION SECURITY READINESS")
    print("Intelligence Beyond Data")
    print("=" * 65)

    config = app.config

    secret = config.get("SECRET_KEY") or ""

    check(
        "Secret key minimum length",
        len(secret) >= 32
    )

    check(
        "Debug mode disabled",
        not app.debug
    )

    check(
        "Testing mode disabled",
        not app.testing
    )

    check(
        "CSRF protection enabled",
        config.get("WTF_CSRF_ENABLED") is True
    )

    check(
        "HTTP-only session cookies",
        config.get("SESSION_COOKIE_HTTPONLY") is True
    )

    check(
        "Secure HTTPS session cookies",
        config.get("SESSION_COOKIE_SECURE") is True
    )

    check(
        "SameSite cookie protection",
        config.get("SESSION_COOKIE_SAMESITE")
        in ("Lax", "Strict")
    )

    check(
        "Secure remember-me cookies",
        config.get("REMEMBER_COOKIE_SECURE") is True
    )

    check(
        "Demo payments disabled",
        not config.get("PAYMENT_TEST_MODE")
    )

    check(
        "Production environment",
        config.get("APP_ENV") == "production"
    )

    check(
        "Upload size limit configured",
        isinstance(config.get("MAX_CONTENT_LENGTH"), int)
        and config["MAX_CONTENT_LENGTH"] > 0
    )

    check(
        "Persistent rate limiting",
        str(config.get("RATELIMIT_STORAGE_URI", ""))
        .startswith(("redis://", "rediss://"))
    )

    database_url = make_url(
        config["SQLALCHEMY_DATABASE_URI"]
    )

    check(
        "Production database configured",
        database_url.get_backend_name() == "postgresql"
    )

    gitignore = Path(".gitignore")

    ignored = (
        gitignore.read_text(encoding="utf-8")
        .splitlines()
        if gitignore.exists()
        else []
    )

    check(
        "Environment file ignore rule",
        ".env" in ignored
    )

    check(
        "Private instance ignore rule",
        any(
            item.strip() in ("instance", "instance/")
            for item in ignored
        )
    )

    client = app.test_client()

    private_routes = [
        "/dashboard",
        "/intelligence-tools",
        "/dataset-analyzer",
        "/predictive-intelligence",
        "/analysis-history"
    ]

    for route in private_routes:

        response = client.get(route)

        check(
            f"Protected route {route}",
            response.status_code in (302, 401, 403)
        )

    sensitive_paths = [
        "/.env",
        "/instance/marketnova.db",
        "/instance/owner_access.json",
        "/static/.env"
    ]

    for route in sensitive_paths:

        response = client.get(route)

        check(
            f"Private resource blocked: {route}",
            response.status_code in (403, 404)
        )

    total = len(results)
    passed = sum(results)

    print("\n" + "=" * 65)
    print("PRODUCTION READINESS SUMMARY")
    print("=" * 65)

    print(f"Total checks: {total}")
    print(f"Passed: {passed}")
    print(f"Review required: {total - passed}")
    print(f"Pass rate: {passed / total * 100:.2f}%")

    if passed == total:
        print("CONFIGURATION CHECKS PASSED")
    else:
        print("PRODUCTION CONFIGURATION REVIEW REQUIRED")

    return passed == total


if __name__ == "__main__":

    raise SystemExit(
        0 if production_audit() else 1
    )