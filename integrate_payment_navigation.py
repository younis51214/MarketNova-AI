import re
import shutil

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


# ==============================================
# FILE CONFIGURATION
# ==============================================

base_file = Path("templates/base.html")

dashboard_file = Path("templates/dashboard.html")

profile_file = Path("templates/profile.html")

files = [
    base_file,
    dashboard_file,
    profile_file
]

updates = {}

history_url = "{{ url_for('payment_history.history') }}"


# ==============================================
# SAFE NAVIGATION INTEGRATION
# ==============================================

def add_history_link(
    content,
    pattern,
    expected_count,
    dashboard=False
):

    if history_url in content:

        return content

    def replacement(match):

        original = match.group(0)

        if dashboard:

            new_link = original.replace(
                'href="/pricing"',
                f'href="{history_url}"'
            )

            new_link = new_link.replace(
                "Subscription Plans",
                "Payment History"
            )

            # Remove duplicated HTML IDs if present.

            new_link = re.sub(
                r'\s+id="[^"]*"',
                "",
                new_link
            )

        else:

            new_link = (
                f'<a href="{history_url}">\n'
                '    Payment History\n'
                '</a>'
            )

        return (
            original
            + "\n\n"
            + new_link
        )

    updated, count = re.subn(
        pattern,
        replacement,
        content,
        flags=re.DOTALL
    )

    if count != expected_count:

        raise RuntimeError(
            f"Expected {expected_count} navigation links, "
            f"but found {count}. No files changed."
        )

    return updated


# ==============================================
# ACCOUNT DROPDOWN MENUS
# ==============================================

base_code = base_file.read_text(
    encoding="utf-8"
)

base_pattern = (
    r'<a\s+href="\{\{\s*'
    r"url_for\('profile'\)"
    r'\s*\}\}"\s*>\s*'
    r'My Profile\s*</a>'
)

updates[base_file] = add_history_link(

    base_code,

    base_pattern,

    expected_count=2

)


# ==============================================
# DASHBOARD SIDEBAR
# ==============================================

dashboard_code = dashboard_file.read_text(
    encoding="utf-8"
)

dashboard_pattern = (
    r'<a\s+href="/pricing"\s+'
    r'title="Subscription Plans"\s*>'
    r'(?:(?!</a>).)*'
    r'<span>Subscription Plans</span>'
    r'(?:(?!</a>).)*</a>'
)

updates[dashboard_file] = add_history_link(

    dashboard_code,

    dashboard_pattern,

    expected_count=1,

    dashboard=True

)


# ==============================================
# PROFILE NAVIGATION
# ==============================================

profile_code = profile_file.read_text(
    encoding="utf-8"
)

profile_pattern = (
    r'<a\s+href="\{\{\s*'
    r"url_for\('dashboard'\)"
    r'\s*\}\}"\s*>\s*'
    r'Dashboard\s*</a>'
)

updates[profile_file] = add_history_link(

    profile_code,

    profile_pattern,

    expected_count=1

)


# ==============================================
# VALIDATE ALL TEMPLATES
# ==============================================

environment = Environment()

for file, content in updates.items():

    environment.parse(content)

    if history_url not in content:

        raise RuntimeError(
            f"Payment History link missing: {file}"
        )


# ==============================================
# CREATE AUTOMATIC BACKUPS
# ==============================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

backups = {}

for file in files:

    backup = file.with_name(

        file.name

        + f".navigation_{timestamp}.bak"

    )

    shutil.copy2(
        file,
        backup
    )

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

except Exception:

    for file, backup in backups.items():

        shutil.copy2(
            backup,
            file
        )

    raise


# ==============================================
# INTEGRATION REPORT
# ==============================================

print("=" * 60)

print("MARKETNOVA AI - PAYMENT HISTORY NAVIGATION")

print("=" * 60)

print("Template Backups: Created")

print("Template Syntax: Valid")

print("Account Dropdown Menus: Connected")

print("Dashboard Sidebar: Connected")

print("Profile Navigation: Connected")

print("Existing Logout Security: Unchanged")

print("Payment History Navigation: Integrated")

print("=" * 60)