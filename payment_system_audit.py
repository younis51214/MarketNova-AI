# ==============================================
# MARKETNOVA AI
# PAYMENT SYSTEM AUDIT
# Intelligence Beyond Data
# ==============================================

from pathlib import Path
from sqlalchemy import inspect, text

from app import app
from extensions import db

from payment_service import is_test_mode_enabled


def heading(title):

    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


heading("1. APPLICATION CONFIGURATION")

with app.app_context():

    print("Environment:", app.config.get("APP_ENV"))

    print("Debug:", app.debug)

    print("Test payments:", is_test_mode_enabled())

    print("CSRF:", app.config.get("WTF_CSRF_ENABLED"))

    print(
        "Session protection:",
        app.config.get("SESSION_COOKIE_HTTPONLY")
    )

    heading("2. DATABASE INTEGRITY")

    inspector = inspect(db.engine)

    tables = inspector.get_table_names()

    print("Database engine:", db.engine.dialect.name)

    print("Total tables:", len(tables))

    if db.engine.dialect.name == "sqlite":

        result = db.session.execute(
            text("PRAGMA integrity_check")
        ).scalar()

        print("Database integrity:", result)

        foreign_keys = db.session.execute(
            text("PRAGMA foreign_keys")
        ).scalar()

        print("Foreign key enforcement:", foreign_keys)

        violations = db.session.execute(
            text("PRAGMA foreign_key_check")
        ).fetchall()

        print("Foreign key violations:", len(violations))

    heading("3. DATABASE RECORD COUNTS")

    required_tables = [

        "users",
        "datasets",
        "dataset_analyses",
        "payment_transactions",
        "demo_subscriptions",
        "subscription_changes",
        "usage_counters"

    ]

    for table in required_tables:

        if table not in tables:

            print(table, ": MISSING")
            continue

        count = db.session.execute(

            text(f"SELECT COUNT(*) FROM {table}")

        ).scalar()

        print(f"{table}: {count}")

    heading("4. PAYMENT STATUS SUMMARY")

    if "payment_transactions" in tables:

        records = db.session.execute(text("""

            SELECT payment_status, COUNT(*)

            FROM payment_transactions

            GROUP BY payment_status

        """)).fetchall()

        for status, count in records:

            print(status, ":", count)

        if not records:

            print("No payment records.")

    heading("5. SUBSCRIPTION STATUS SUMMARY")

    if "demo_subscriptions" in tables:

        records = db.session.execute(text("""

            SELECT plan_name,
                   subscription_status,
                   COUNT(*)

            FROM demo_subscriptions

            GROUP BY plan_name, subscription_status

        """)).fetchall()

        for plan, status, count in records:

            print(plan, "|", status, "|", count)

        if not records:

            print("No demo subscriptions.")

    heading("6. SCHEDULED CHANGES")

    if "subscription_changes" in tables:

        records = db.session.execute(text("""

            SELECT change_type, status, COUNT(*)

            FROM subscription_changes

            GROUP BY change_type, status

        """)).fetchall()

        for change, status, count in records:

            print(change, "|", status, "|", count)

        if not records:

            print("No scheduled changes.")

    heading("7. UNACTIVATED SUCCESSFUL PAYMENTS")

    if {

        "payment_transactions",
        "demo_subscriptions"

    }.issubset(tables):

        count = db.session.execute(text("""

            SELECT COUNT(*)

            FROM payment_transactions AS p

            LEFT JOIN demo_subscriptions AS s

            ON p.id = s.payment_id

            WHERE p.payment_status = 'succeeded'

            AND p.payment_mode = 'test'

            AND s.id IS NULL

        """)).scalar()

        print("Payments requiring review:", count)

    heading("8. DUPLICATE ACTIVE SUBSCRIPTIONS")

    if "demo_subscriptions" in tables:

        records = db.session.execute(text("""

            SELECT user_id, COUNT(*)

            FROM demo_subscriptions

            WHERE subscription_status = 'active'

            GROUP BY user_id

            HAVING COUNT(*) > 1

        """)).fetchall()

        print("Duplicate active groups:", len(records))

    heading("9. SUBSCRIPTION DATABASE INDEXES")

    for table in [

        "payment_transactions",
        "demo_subscriptions",
        "subscription_changes"

    ]:

        if table not in tables:
            continue

        print("\nTable:", table)

        for index in inspector.get_indexes(table):

            print(

                index["name"],

                "| Unique:", index.get("unique")

            )

    db.session.rollback()


heading("10. PAYMENT AND SUBSCRIPTION ROUTES")

for rule in sorted(

    app.url_map.iter_rules(),

    key=lambda item: item.rule

):

    if any(

        keyword in rule.rule

        for keyword in [

            "subscription",
            "payment",
            "checkout",
            "invoice",
            "usage-limits"

        ]

    ):

        methods = sorted(

            rule.methods - {"HEAD", "OPTIONS"}

        )

        print(

            ",".join(methods),

            rule.rule

        )


heading("11. PROJECT MODULE VERIFICATION")

files = [

    "payment_service.py",
    "payment_routes.py",
    "payment_models.py",
    "subscription_routes.py",
    "subscription_models.py",
    "subscription_activation.py",
    "subscription_change_models.py",
    "subscription_change_routes.py",
    "services/subscription_service.py",
    "services/subscription_lifecycle.py",
    "services/subscription_change_service.py",
    "services/subscription_change_executor.py",
    "services/subscription_cancellation_service.py",
    "services/subscription_renewal_service.py",
    "templates/subscription.html",
    "templates/checkout.html",
    "static/js/modules/subscription_management.js",
    "static/css/modules/subscription_management.css"

]

available = 0

for filename in files:

    path = Path(filename)

    if path.is_file() and path.stat().st_size > 0:

        available += 1

        print("[PASS]", filename)

    else:

        print("[MISSING]", filename)


heading("FINAL AUDIT REPORT")

print("Available modules:", available)

print("Expected modules:", len(files))

print("Missing modules:", len(files) - available)

print("Audit completed.")

print("No payment or subscription updates requested.")

print("=" * 60)