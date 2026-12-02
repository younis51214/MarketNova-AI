from pathlib import Path
from datetime import datetime
from jinja2 import Environment

import re
import shutil


# ==============================================
# FILE CONFIGURATION
# ==============================================

subscription_file = Path("subscription_routes.py")
payment_file = Path("payment_routes.py")
checkout_file = Path("templates/checkout.html")

subscription_code = subscription_file.read_text(
    encoding="utf-8"
)

payment_code = payment_file.read_text(
    encoding="utf-8"
)

checkout_code = checkout_file.read_text(
    encoding="utf-8"
)


# ==============================================
# PREVENT DUPLICATE INTEGRATION
# ==============================================

if "SECURE PAYMENT CHECKOUT INTEGRATION" in subscription_code:

    print("Payment checkout already integrated.")

    raise SystemExit(0)


# ==============================================
# CONNECT PAYMENT REFERENCE
# ==============================================

old_checkout = '    # OPEN CHECKOUT WITHOUT RE-LOGIN'

new_checkout = '''
    # SECURE PAYMENT CHECKOUT INTEGRATION

    from payment_routes import create_payment_reference

    payment_reference = create_payment_reference(
        plan,
        billing
    )

    checkout_data["payment_reference"] = (
        payment_reference
    )

    checkout_data["payment_enabled"] = bool(
        payment_reference
    )


    # OPEN CHECKOUT WITHOUT RE-LOGIN
'''.strip("\n")

if subscription_code.count(old_checkout) != 1:

    raise RuntimeError(
        "Checkout integration location not found."
    )

subscription_code = subscription_code.replace(
    old_checkout,
    new_checkout,
    1
)


# ==============================================
# PAYMENT REFERENCE EXPIRATION
# ==============================================

payment_code = payment_code.replace(
    "import secrets",
    "import secrets\nimport time",
    1
)

old_reference = '"reference": reference,'

new_reference = '''
"reference": reference,

        "expires_at": int(time.time()) + 600,
'''.strip()

if payment_code.count(old_reference) != 1:

    raise RuntimeError(
        "Payment reference block not found."
    )

payment_code = payment_code.replace(
    old_reference,
    new_reference,
    1
)


# ==============================================
# VERIFY PAYMENT REFERENCE EXPIRATION
# ==============================================

old_validation = '    reference = request.form.get('

new_validation = '''
    # VERIFY PAYMENT REFERENCE EXPIRATION

    expires_at = payment_request.get(
        "expires_at", 0
    )

    if (
        not isinstance(expires_at, int)
        or int(time.time()) >= expires_at
    ):

        session.pop(
            "payment_request",
            None
        )

        flash(
            "Payment session expired. Please select your plan again.",
            "error"
        )

        return redirect(
            url_for("pricing")
        )

    reference = request.form.get(
'''.lstrip("\n").rstrip("\n")

if payment_code.count(old_validation) != 1:

    raise RuntimeError(
        "Payment validation block not found."
    )

payment_code = payment_code.replace(
    old_validation,
    new_validation,
    1
)


# ==============================================
# SECURE PAYMENT BUTTON
# ==============================================

button_pattern = (
    r'<button\s+'
    r'class="primary-button"\s+'
    r'type="button"\s+'
    r'disabled\s*>\s*'
    r'Payment Coming Soon\s*'
    r'</button>'
)

new_button = '''
{% if checkout.payment_enabled %}

    <form
        method="POST"
        action="{{ url_for('payment.process_payment') }}"
        autocomplete="off">

        <input
            type="hidden"
            name="csrf_token"
            value="{{ csrf_token() }}">

        <input
            type="hidden"
            name="payment_reference"
            value="{{ checkout.payment_reference }}">

        <button
            class="primary-button"
            type="submit">

            Complete Test Payment

        </button>

    </form>

    <p style="
        text-align:center;
        font-size:12px;
        opacity:0.75;
        margin-top:12px;
    ">

        Secure test payment.
        No real money will be deducted.

    </p>

{% elif checkout.plan_id == "free" %}

    <button
        class="primary-button"
        type="button"
        disabled>

        No Payment Required

    </button>

{% else %}

    <button
        class="primary-button"
        type="button"
        disabled>

        Payment Currently Unavailable

    </button>

{% endif %}
'''

checkout_code, replaced = re.subn(
    button_pattern,
    lambda match: new_button,
    checkout_code
)

if replaced != 1:

    raise RuntimeError(
        "Original payment button not found safely."
    )


# ==============================================
# VALIDATE ALL UPDATED FILES
# ==============================================

compile(
    subscription_code,
    str(subscription_file),
    "exec"
)

compile(
    payment_code,
    str(payment_file),
    "exec"
)

Environment().parse(checkout_code)


# ==============================================
# CREATE BACKUPS
# ==============================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

updates = {

    subscription_file: subscription_code,

    payment_file: payment_code,

    checkout_file: checkout_code

}

backups = {}

for file in updates:

    backup = file.with_name(
        file.name + f".payment_{timestamp}.bak"
    )

    shutil.copy2(file, backup)

    backups[file] = backup


# ==============================================
# SAVE UPDATED FILES
# ==============================================

try:

    for file, content in updates.items():

        file.write_text(
            content,
            encoding="utf-8"
        )

except Exception:

    for file, backup in backups.items():

        shutil.copy2(backup, file)

    raise


# ==============================================
# INTEGRATION REPORT
# ==============================================

print("=" * 55)

print("MARKETNOVA AI - SECURE PAYMENT CHECKOUT")

print("=" * 55)

print("File Backups: Created")
print("Python Syntax: Valid")
print("Checkout Template: Valid")
print("Payment Reference: Connected")
print("Reference Expiry: 10 Minutes")
print("CSRF Token: Added")
print("Payment Button: Integrated")
print("Free Plan Handling: Added")
print("Original Design: Preserved")
print("Integration Completed Successfully")

print("=" * 55)