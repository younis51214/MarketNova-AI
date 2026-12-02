import re
import shutil

from pathlib import Path
from datetime import datetime


# ==============================================
# PAYMENT ROUTES FILE
# ==============================================

payment_file = Path("payment_routes.py")

source = payment_file.read_text(
    encoding="utf-8"
)


# ==============================================
# PREVENT DUPLICATE INTEGRATION
# ==============================================

if "# MARKETNOVA SUBSCRIPTION ACTIVATION" in source:

    print("Subscription Activation Already Integrated")

    raise SystemExit(0)


# ==============================================
# FIND SUCCESSFUL PAYMENT BLOCK
# ==============================================

pattern = (
    r"^([ \t]*)"
    r"if success and transaction is not None:"
    r"[ \t]*$"
)

matches = list(

    re.finditer(

        pattern,

        source,

        flags=re.MULTILINE

    )

)

if len(matches) != 1:

    raise RuntimeError(

        "Successful payment block not found "
        "or multiple blocks detected. "
        "No files changed."

    )

match = matches[0]

indent = match.group(1) + "    "


# ==============================================
# SUBSCRIPTION ACTIVATION CODE
# ==============================================

activation_code = """

# MARKETNOVA SUBSCRIPTION ACTIVATION

from subscription_activation import activate_after_payment

activation_success, subscription, activation_message = (
    activate_after_payment(
        user_id=current_user.id,
        transaction=transaction
    )
)

if activation_success and subscription is not None:

    if subscription.is_valid:

        flash(
            "Demo subscription activated successfully.",
            "success"
        )

else:

    flash(
        "Test payment recorded, but demo subscription "
        "activation could not be completed. "
        "Do not submit another payment.",
        "warning"
    )

"""

formatted_code = "\n".join(

    indent + line if line.strip() else ""

    for line in activation_code.splitlines()

)


# ==============================================
# INSERT ACTIVATION CODE
# ==============================================

position = match.end()

updated_source = (

    source[:position]

    + "\n"

    + formatted_code

    + "\n"

    + source[position:]

)


# ==============================================
# VALIDATE PYTHON SYNTAX
# ==============================================

compile(

    updated_source,

    str(payment_file),

    "exec"

)


# ==============================================
# CREATE AUTOMATIC BACKUP
# ==============================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup_file = payment_file.with_name(

    payment_file.name

    + f".activation_{timestamp}.bak"

)

shutil.copy2(

    payment_file,

    backup_file

)


# ==============================================
# SAVE UPDATED PAYMENT ROUTES
# ==============================================

try:

    payment_file.write_text(

        updated_source,

        encoding="utf-8"

    )

except Exception:

    shutil.copy2(

        backup_file,

        payment_file

    )

    raise


# ==============================================
# INTEGRATION REPORT
# ==============================================

print("=" * 60)

print("MARKETNOVA AI - SUBSCRIPTION ACTIVATION")

print("=" * 60)

print("[PASS] Payment routes backup created")

print("[PASS] Successful payment block detected")

print("[PASS] Subscription activation connected")

print("[PASS] Python syntax validated")

print("[PASS] Existing payment code preserved")

print("=" * 60)

print("SUBSCRIPTION ACTIVATION INTEGRATION COMPLETED")