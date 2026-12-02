# MARKETNOVA AI
# SECURE SUBSCRIPTION UPGRADE INTEGRATION

import ast
import shutil

from pathlib import Path
from datetime import datetime


path = Path("payment_routes.py")

source = path.read_text(encoding="utf-8-sig")

MARKER = "MARKETNOVA_SECURE_UPGRADE_V1"

if MARKER in source:
    raise SystemExit("Upgrade protection already integrated.")


def replace_once(old, new):

    global source

    if source.count(old) != 1:
        raise RuntimeError(
            "Expected payment structure not recognized."
        )

    source = source.replace(old, new, 1)


# ==============================================
# IMPORT SUBSCRIPTION SECURITY
# ==============================================

replace_once(

    "import secrets\nimport time",

    """import secrets
import time
import re

# MARKETNOVA_SECURE_UPGRADE_V1

from owner_access import is_owner_account

from services.subscription_lifecycle import (
    get_transition_policy,
    SubscriptionLifecycleError
)

from services.subscription_service import (
    get_current_demo_plan
)
"""
)


# ==============================================
# CENTRAL UPGRADE VALIDATION
# ==============================================

replace_once(

    "def create_payment_reference(plan, billing):",

    """def validate_upgrade_access(plan):

    if not verified_account():

        return False, "Account verification required."

    if is_owner_account():

        return False, (
            "Owner accounts do not require payment."
        )

    if not is_test_mode_enabled():

        return False, "Test payments are unavailable."

    try:

        current_plan = get_current_demo_plan(
            current_user.id
        )

        policy = get_transition_policy(
            current_plan,
            plan
        )

        if not policy.get("allowed"):

            return False, policy.get(
                "message",
                "Plan change is unavailable."
            )

        if policy.get("action") != "upgrade":

            return False, (
                "Please manage downgrades and renewals "
                "from your subscription settings."
            )

        return True, "Upgrade authorized."

    except SubscriptionLifecycleError:

        return False, "Invalid subscription transition."


def create_payment_reference(plan, billing):"""
)


# ==============================================
# PROTECT PAYMENT REFERENCE CREATION
# ==============================================

replace_once(

    "    reference = secrets.token_hex(32)",

    """    allowed, message = validate_upgrade_access(plan)

    if not allowed:

        session.pop("payment_request", None)

        flash(message, "warning")

        return None

    reference = secrets.token_hex(32)"""
)


# ==============================================
# BIND PAYMENT TO CURRENT PLAN
# ==============================================

replace_once(

    '        "billing": billing\n',

    '''        "billing": billing,

        "original_plan": get_current_demo_plan(
            current_user.id
        )
'''
)


# ==============================================
# SECURE REFERENCE FORMAT VALIDATION
# ==============================================

replace_once(

    """        not isinstance(saved_reference, str)
        or len(reference) != 64""",

    """        not isinstance(saved_reference, str)

        or re.fullmatch(
            r"[a-f0-9]{64}",
            reference
        ) is None

        or re.fullmatch(
            r"[a-f0-9]{64}",
            saved_reference
        ) is None"""
)


# ==============================================
# VALIDATE AGAIN BEFORE PAYMENT
# ==============================================

replace_once(

    "    # PAYMENT AMOUNT IS CALCULATED",

    """    allowed, upgrade_message = validate_upgrade_access(
        plan
    )

    if not allowed:

        session.pop("payment_request", None)

        flash(upgrade_message, "warning")

        return redirect("/my-subscription", code=303)

    current_plan = get_current_demo_plan(
        current_user.id
    )

    if payment_request.get("original_plan") != current_plan:

        session.pop("payment_request", None)

        flash(
            "Your subscription has changed. "
            "Please select your plan again.",
            "warning"
        )

        return redirect("/my-subscription", code=303)

    # PAYMENT AMOUNT IS CALCULATED"""
)


# ==============================================
# VALIDATE UPDATED SOURCE
# ==============================================

ast.parse(source)

compile(source, str(path), "exec")

print("[PASS] Python syntax validated.")


# ==============================================
# CREATE BACKUP
# ==============================================

backup = Path("instance/backups") / (
    "subscription_upgrade_"
    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(
    path,
    backup / "payment_routes.py"
)

print("[PASS] Original payment file backed up.")


# ==============================================
# SAVE AND VERIFY
# ==============================================

try:

    path.write_text(
        source,
        encoding="utf-8"
    )

    from app import app

    routes = {
        rule.rule
        for rule in app.url_map.iter_rules()
    }

    required_routes = {
        "/payment/process",
        "/payment/failed",
        "/api/payments/history",
        "/api/payments/preview"
    }

    if not required_routes.issubset(routes):

        raise RuntimeError(
            "Required payment routes missing."
        )

    print("[PASS] Payment routes verified.")

except Exception:

    shutil.copy2(
        backup / "payment_routes.py",
        path
    )

    print("[ROLLBACK] Original payment file restored.")

    raise


print("[PASS] Owner payment exemption integrated.")
print("[PASS] Upgrade eligibility validation integrated.")
print("[PASS] Payment reference validation strengthened.")
print("[PASS] Changed subscription detection integrated.")
print("[PASS] Existing payment routes preserved.")

print("=" * 55)
print("SUBSCRIPTION UPGRADE PROTECTION INTEGRATED")
print("=" * 55)