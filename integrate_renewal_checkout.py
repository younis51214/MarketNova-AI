# ==============================================
# MARKETNOVA AI
# RENEWAL CHECKOUT INTEGRATION
# Intelligence Beyond Data
# ==============================================

import ast
import shutil

from pathlib import Path
from datetime import datetime


path = Path("payment_routes.py")

source = path.read_text(encoding="utf-8-sig")

MARKER = "MARKETNOVA_RENEWAL_CHECKOUT_V1"

if MARKER in source:

    raise SystemExit(
        "Renewal checkout already integrated."
    )


# ==============================================
# VERIFY EXISTING BACKEND
# ==============================================

backend = Path(
    "services/subscription_service.py"
).read_text(encoding="utf-8-sig")

if "MARKETNOVA_RENEWAL_V1" not in backend:

    raise RuntimeError(
        "Renewal backend integration required."
    )


tree = ast.parse(source)

functions = {

    node.name: node

    for node in tree.body

    if isinstance(node, ast.FunctionDef)

}

required = {

    "validate_upgrade_access",

    "create_payment_reference",

    "process_payment"

}

if not required.issubset(functions):

    raise RuntimeError(
        "Existing payment protection not recognized."
    )


# ==============================================
# SECURE CHECKOUT AUTHORIZATION
# ==============================================

replacement = '''
# MARKETNOVA_RENEWAL_CHECKOUT_V1

def validate_upgrade_access(plan):

    from owner_access import is_owner_account

    from services.subscription_service import (
        get_active_subscription
    )

    from subscription_change_models import (
        SubscriptionChange
    )

    from flask import current_app

    if not verified_account():

        return False, "Verified account required."

    if is_owner_account():

        return False, "Owner account requires no payment."

    if not is_test_mode_enabled():

        return False, "Test payments are disabled."

    levels = {

        "free": 0,

        "starter": 1,

        "growth": 2,

        "scale": 3

    }

    if not isinstance(plan, str):

        return False, "Invalid subscription plan."

    if plan not in {"starter", "growth", "scale"}:

        return False, "Invalid paid plan."

    try:

        active = get_active_subscription(
            current_user.id
        )

        current_plan = (
            active.plan_name
            if active is not None
            else "free"
        )

        if current_plan not in levels:

            return False, "Invalid current plan."

        if levels[plan] < levels[current_plan]:

            return (
                False,
                "Use subscription downgrade instead."
            )

        pending = SubscriptionChange.query.filter(

            SubscriptionChange.user_id
            == current_user.id,

            SubscriptionChange.subscription_mode
            == "test",

            SubscriptionChange.status.in_(
                ("pending", "awaiting_payment")
            )

        ).first()

        if pending is not None:

            return (

                False,

                "Resolve your scheduled subscription "
                "change before making another payment."

            )

        if plan == current_plan:

            if active is None or not active.is_valid:

                return False, "Active subscription required."

            return True, "Renewal authorized."

        return True, "Upgrade authorized."

    except Exception:

        current_app.logger.exception(
            "Checkout authorization failed."
        )

        return False, "Checkout temporarily unavailable."

'''


# ==============================================
# REPLACE AUTHORIZATION FUNCTION
# ==============================================

node = functions["validate_upgrade_access"]

lines = source.splitlines(keepends=True)

lines[
    node.lineno - 1:node.end_lineno
] = [replacement + "\n"]

updated_source = "".join(lines)


# ==============================================
# VERIFY PAYMENT SECURITY STRUCTURE
# ==============================================

updated_tree = ast.parse(updated_source)

updated_functions = {

    node.name: node

    for node in updated_tree.body

    if isinstance(node, ast.FunctionDef)

}

for name in (

    "create_payment_reference",

    "process_payment"

):

    function = updated_functions[name]

    calls = [

        item for item in ast.walk(function)

        if isinstance(item, ast.Call)

        and isinstance(item.func, ast.Name)

        and item.func.id == "validate_upgrade_access"

    ]

    if not calls:

        raise RuntimeError(
            f"Authorization missing from {name}."
        )


process_source = ast.get_source_segment(

    updated_source,

    updated_functions["process_payment"]

)

if "original_plan" not in process_source:

    raise RuntimeError(
        "Original plan verification missing."
    )

compile(

    updated_source,

    str(path),

    "exec"

)

print("[PASS] Checkout syntax validated.")

print("[PASS] Existing authorization calls preserved.")

print("[PASS] Original plan verification preserved.")


# ==============================================
# CREATE BACKUP
# ==============================================

backup = Path("instance/backups") / (

    "renewal_checkout_"

    + datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

)

backup.mkdir(

    parents=True,

    exist_ok=True

)

shutil.copy2(

    path,

    backup / path.name

)

print("[PASS] Original payment routes backed up.")


# ==============================================
# SAVE AND VERIFY
# ==============================================

try:

    path.write_text(

        updated_source,

        encoding="utf-8"

    )

    from app import app

    from payment_routes import (
        validate_upgrade_access
    )

    from unittest.mock import patch

    from types import SimpleNamespace

    from subscription_change_models import (
        SubscriptionChange
    )

    routes = {

        (rule.rule, method)

        for rule in app.url_map.iter_rules()

        for method in rule.methods

    }

    if ("/payment/process", "POST") not in routes:

        raise RuntimeError(
            "Payment processing route missing."
        )

    if ("/checkout", "GET") not in routes:

        raise RuntimeError(
            "Checkout route missing."
        )

    if not app.config.get(
        "WTF_CSRF_ENABLED", True
    ):

        raise RuntimeError(
            "CSRF protection disabled."
        )

    if not app.config.get(
        "WTF_CSRF_CHECK_DEFAULT", True
    ):

        raise RuntimeError(
            "Default CSRF checking disabled."
        )

    if "csrf" not in app.extensions:

        raise RuntimeError(
            "CSRF extension unavailable."
        )

    print("[PASS] Checkout and payment routes verified.")

    print("[PASS] CSRF configuration verified.")

    with app.test_request_context():

        with patch(
            "payment_routes.verified_account",
            return_value=False
        ):

            allowed, message = (
                validate_upgrade_access("growth")
            )

            if allowed:

                raise RuntimeError(
                    "Guest authorization failed."
                )

    print("[PASS] Guest payment authorization blocked.")

    print("[PASS] Renewal checkout authorization installed.")

except Exception:

    shutil.copy2(

        backup / path.name,

        path

    )

    print("[ROLLBACK] Original payment routes restored.")

    raise


print("=" * 55)

print("RENEWAL CHECKOUT INTEGRATED")

print("=" * 55)