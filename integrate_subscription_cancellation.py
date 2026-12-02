# ==============================================
# MARKETNOVA AI
# SUBSCRIPTION CANCELLATION INTEGRATION
# Intelligence Beyond Data
# ==============================================

import shutil
import re

from pathlib import Path
from datetime import datetime


routes_path = Path(
    "subscription_change_routes.py"
)

executor_path = Path(
    "services/subscription_change_executor.py"
)

routes_source = routes_path.read_text(
    encoding="utf-8-sig"
)

executor_source = executor_path.read_text(
    encoding="utf-8-sig"
)

MARKER = "MARKETNOVA_CANCELLATION_V1"


if MARKER in routes_source:

    raise SystemExit(
        "Cancellation integration already exists."
    )


# ==============================================
# CANCELLATION API IMPORTS AND ROUTES
# ==============================================

cancellation_routes = '''

# MARKETNOVA_CANCELLATION_V1

from services.subscription_cancellation_service import (
    schedule_cancellation,
    reverse_cancellation
)


# ==============================================
# SCHEDULE SUBSCRIPTION CANCELLATION
# ==============================================

@subscription_change_bp.post(
    "/api/subscriptions/cancel"
)
@limiter.limit("5 per minute")
def cancel_subscription():

    success, change, message = (
        schedule_cancellation()
    )

    return jsonify({

        "status": (
            "success" if success else "error"
        ),

        "message": message,

        "scheduled_change": change

    }), 200 if success else 409


# ==============================================
# REVERSE SUBSCRIPTION CANCELLATION
# ==============================================

@subscription_change_bp.post(
    "/api/subscriptions/cancel/reverse"
)
@limiter.limit("5 per minute")
def reverse_subscription_cancellation():

    success, message = reverse_cancellation()

    return jsonify({

        "status": (
            "success" if success else "error"
        ),

        "message": message

    }), 200 if success else 409

'''


updated_routes = (
    routes_source.rstrip()
    + "\n\n"
    + cancellation_routes
)


# ==============================================
# UPDATE AUTOMATIC EXECUTION ENGINE
# ==============================================

pattern = (
    r'SubscriptionChange\.change_type'
    r'\s*==\s*"downgrade"'
)

replacement = (
    'SubscriptionChange.change_type.in_(\n'
    '                ("downgrade", "cancel")\n'
    '            )'
)

updated_executor, count = re.subn(

    pattern,

    replacement,

    executor_source

)

if count != 1:

    raise RuntimeError(
        "Expected executor structure not recognized."
    )


# ==============================================
# PROTECT CANCELLATION TARGET
# ==============================================

old_target = (
    '            if change.target_plan == "free":'
)

new_target = '''            if (
                change.change_type == "cancel"
                and change.target_plan != "free"
            ):

                change.status = "failed"

                change.updated_at = now

                result["failed"] += 1

                continue

            if change.target_plan == "free":'''


if updated_executor.count(old_target) != 1:

    raise RuntimeError(
        "Expected target plan structure not recognized."
    )

updated_executor = updated_executor.replace(

    old_target,

    new_target,

    1

)


# ==============================================
# VALIDATE PYTHON SOURCE
# ==============================================

compile(

    updated_routes,

    str(routes_path),

    "exec"

)

compile(

    updated_executor,

    str(executor_path),

    "exec"

)

print("[PASS] Cancellation API syntax validated.")

print("[PASS] Execution engine syntax validated.")


# ==============================================
# CREATE SAFE BACKUPS
# ==============================================

backup = Path("instance/backups") / (

    "subscription_cancellation_"

    + datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

)

backup.mkdir(
    parents=True,
    exist_ok=True
)

files = {

    routes_path: updated_routes,

    executor_path: updated_executor

}

for path in files:

    shutil.copy2(

        path,

        backup / path.name

    )

print("[PASS] Original files backed up.")


# ==============================================
# SAVE AND VERIFY
# ==============================================

try:

    for path, content in files.items():

        path.write_text(

            content,

            encoding="utf-8"

        )

    from app import app

    from extensions import db

    from sqlalchemy import inspect

    registered_routes = {

        (rule.rule, method)

        for rule in app.url_map.iter_rules()

        for method in rule.methods

    }

    required_routes = {

        (
            "/api/subscriptions/cancel",
            "POST"
        ),

        (
            "/api/subscriptions/cancel/reverse",
            "POST"
        ),

        (
            "/api/subscriptions/downgrade",
            "POST"
        ),

        (
            "/api/subscriptions/downgrade/cancel",
            "POST"
        )

    }

    if not required_routes.issubset(
        registered_routes
    ):

        raise RuntimeError(
            "Required subscription routes missing."
        )

    if not app.config.get(
        "WTF_CSRF_ENABLED", True
    ):

        raise RuntimeError(
            "CSRF protection is disabled."
        )

    if not app.config.get(
        "WTF_CSRF_CHECK_DEFAULT", True
    ):

        raise RuntimeError(
            "Default CSRF checking is disabled."
        )

    if "csrf" not in app.extensions:

        raise RuntimeError(
            "CSRF extension unavailable."
        )

    with app.app_context():

        if not inspect(db.engine).has_table(
            "subscription_changes"
        ):

            raise RuntimeError(
                "Subscription change table missing."
            )

    print("[PASS] Subscription database verified.")

    print("[PASS] Cancellation routes registered.")

    print("[PASS] Existing downgrade routes preserved.")

    print("[PASS] CSRF configuration verified.")

    print("[PASS] Cancellation execution integrated.")

except Exception:

    for path in files:

        shutil.copy2(

            backup / path.name,

            path

        )

    print("[ROLLBACK] Original files restored.")

    raise


print("=" * 55)

print(
    "SUBSCRIPTION CANCELLATION INTEGRATED"
)

print("=" * 55)