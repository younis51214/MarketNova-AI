import re
import shutil

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


# ==============================================
# CONFIGURATION
# ==============================================

files = [

    Path("templates/base.html"),

    Path("templates/dashboard.html"),

    Path("templates/profile.html")

]

endpoint = "subscription_management.manage_subscription"

subscription_url = (
    "{{ url_for('subscription_management.manage_subscription') }}"
)

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

updates = {}

backups = {}


# ==============================================
# FIND EXISTING PAYMENT HISTORY LINKS
# ==============================================

pattern = re.compile(

    r'<a\b[^>]*href\s*=\s*["\']'
    r'\{\{\s*url_for\(\s*'
    r'["\']payment_history\.history["\']'
    r'\s*\)\s*\}\}'
    r'["\'][^>]*>.*?</a>',

    flags=re.IGNORECASE | re.DOTALL

)


# ==============================================
# CREATE SUBSCRIPTION NAVIGATION LINK
# ==============================================

def create_subscription_link(match):

    original = match.group(0)

    new_link = original.replace(

        "payment_history.history",

        endpoint

    )

    new_link = re.sub(

        r"Payment\s+History",

        "My Subscription",

        new_link,

        flags=re.IGNORECASE

    )

    new_link = re.sub(

        r'\s+id\s*=\s*["\'][^"\']*["\']',

        "",

        new_link

    )

    if "My Subscription" not in new_link:

        raise RuntimeError(
            "Subscription link label could not be created."
        )

    return new_link + "\n" + original


# ==============================================
# DEMO SUBSCRIPTION STATUS CARD
# ==============================================

subscription_card = """

<!-- MARKETNOVA DEMO SUBSCRIPTION CARD -->

{% if current_user.is_authenticated %}

<section style="
    margin: 20px;
    padding: 22px;
    background: #101c30;
    border: 1px solid #0891b2;
    border-radius: 14px;
    color: #e2e8f0;
">

    <div style="
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 16px;
    ">

        <div>

            <div style="
                color: #94a3b8;
                font-size: 12px;
                letter-spacing: 1px;
            ">
                CURRENT DEMO PLAN
            </div>

            <h2 style="
                color: #22d3ee;
                margin: 6px 0;
                font-size: 25px;
            ">

                {{ demo_plan | default('free') | title }} Plan

            </h2>

            {% if demo_subscription_active %}

                <p style="
                    color: #4ade80;
                    font-size: 13px;
                ">
                    Active Demo Subscription
                </p>

                <p style="
                    color: #94a3b8;
                    font-size: 13px;
                ">

                    {{ demo_remaining_days }} days remaining

                </p>

            {% else %}

                <p style="
                    color: #94a3b8;
                    font-size: 13px;
                ">
                    Free demo access
                </p>

            {% endif %}

        </div>

        <a href="{{ url_for('subscription_management.manage_subscription') }}"
           style="
                display: inline-block;
                background: #0891b2;
                color: #ffffff;
                padding: 11px 20px;
                border-radius: 8px;
                text-decoration: none;
                font-size: 13px;
                font-weight: 600;
           ">

            Manage Subscription

        </a>

    </div>

    <p style="
        margin-top: 15px;
        color: #94a3b8;
        font-size: 11px;
    ">

        Demo subscription only.
        No real payment or paid access is granted.

    </p>

</section>

{% endif %}

<!-- END MARKETNOVA DEMO SUBSCRIPTION CARD -->

"""


# ==============================================
# PREPARE TEMPLATE UPDATES
# ==============================================

for file in files:

    if not file.is_file():

        raise RuntimeError(
            f"Required template missing: {file}"
        )

    source = file.read_text(
        encoding="utf-8"
    )

    updated = source

    if endpoint not in source:

        updated, count = pattern.subn(

            create_subscription_link,

            updated

        )

        if count == 0:

            raise RuntimeError(
                f"Payment History link not found: {file}"
            )

        print(
            f"[PASS] {file.name}: "
            f"{count} navigation links prepared"
        )

    else:

        print(
            f"[SKIP] {file.name}: "
            "Subscription navigation already exists"
        )


    # Add demo plan card to dashboard and profile.

    if file.name in (
        "dashboard.html",
        "profile.html"
    ):

        if "MARKETNOVA DEMO SUBSCRIPTION CARD" not in updated:

            main_matches = list(

                re.finditer(

                    r"<main\b[^>]*>",

                    updated,

                    flags=re.IGNORECASE

                )

            )

            if len(main_matches) == 1:

                position = main_matches[0].end()

                updated = (

                    updated[:position]

                    + "\n"

                    + subscription_card

                    + updated[position:]

                )

                print(
                    f"[PASS] {file.name}: "
                    "Demo subscription card prepared"
                )

            else:

                print(
                    f"[NOTICE] {file.name}: "
                    "Main content location unclear. "
                    "Card insertion skipped."
                )


    # Validate template before saving.

    Environment().parse(updated)

    updates[file] = updated


# ==============================================
# CREATE AUTOMATIC BACKUPS
# ==============================================

for file in updates:

    backup = file.with_name(

        file.name

        + f".subscription_{timestamp}.bak"

    )

    shutil.copy2(file, backup)

    backups[file] = backup


# ==============================================
# SAVE UPDATED TEMPLATES
# ==============================================

try:

    for file, content in updates.items():

        file.write_text(

            content,

            encoding="utf-8"

        )

        print(
            f"[PASS] Updated {file}"
        )

except Exception:

    for file, backup in backups.items():

        shutil.copy2(backup, file)

    raise


# ==============================================
# FINAL REPORT
# ==============================================

print("=" * 60)

print("MARKETNOVA AI - SUBSCRIPTION NAVIGATION")

print("=" * 60)

print("[PASS] Original template backups created")

print("[PASS] My Subscription navigation integrated")

print("[PASS] Jinja template syntax validated")

print("[PASS] Existing payment links preserved")

print("=" * 60)

print("SUBSCRIPTION NAVIGATION INTEGRATION COMPLETED")

print("=" * 60)