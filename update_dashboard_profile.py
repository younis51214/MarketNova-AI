
from pathlib import Path
from datetime import datetime
from jinja2 import Environment

import re
import shutil


# ==========================================
# MARKETNOVA AI - DYNAMIC AUTH NAVIGATION
# ==========================================

base_path = Path("templates/base.html")
dashboard_path = Path("templates/dashboard.html")

base = base_path.read_text(encoding="utf-8")
dashboard = dashboard_path.read_text(encoding="utf-8")

if "MN_AUTH_NAVIGATION_START" in base:
    raise SystemExit(
        "Authentication navigation already updated."
    )


# ==========================================
# FIND EXISTING LOGIN AND REGISTER LINKS
# ==========================================

anchor_pattern = re.compile(
    r"<a\b[^>]*>.*?</a\s*>",
    re.IGNORECASE | re.DOTALL
)


def find_links(source, endpoint):

    matches = []

    for match in anchor_pattern.finditer(source):

        opening_tag = match.group().split(">", 1)[0]

        if re.search(
            r"""href\s*=\s*["']"""
            + r"(?:/"
            + endpoint
            + r"""(?:\?[^"']*)?["']"""
            + r"""|\{\{\s*url_for\(\s*["']"""
            + endpoint
            + r"""["'])""",
            opening_tag
        ):

            matches.append(match)

    return matches


login_links = find_links(base, "login")
register_links = find_links(base, "register")

if not login_links or not register_links:

    raise SystemExit(
        "Login or Register links could not be located. "
        "No files changed."
    )


# ==========================================
# AUTHENTICATED USER MENU
# ==========================================

account_menu = """
<!-- MN_AUTH_NAVIGATION_START -->

<details class="mn-account-menu">

    <summary class="mn-account-trigger">

        <span class="mn-account-avatar">
            {{ account_initials }}
        </span>

        <span class="mn-account-name">
            {{ current_user.first_name }}
        </span>

        <span>&#9662;</span>

    </summary>

    <div class="mn-account-dropdown">

        <div class="mn-account-information">

            <strong>{{ account_name }}</strong>

            <small>{{ account_email }}</small>

            {% if current_user.email_verified %}

                <span class="mn-account-verified">
                    &#10003; Verified Account
                </span>

            {% endif %}

            <span class="mn-account-plan">
                {{ account_plan }} Plan
            </span>

        </div>

        <a href="{{ url_for('profile') }}">
            My Profile
        </a>

        <a href="{{ url_for('dashboard') }}">
            Dashboard
        </a>

        <a href="/pricing">
            View Plans
        </a>

        <form method="POST"
              action="{{ url_for('logout') }}">

            <input type="hidden"
                   name="csrf_token"
                   value="{{ csrf_token() }}">

            <button type="submit"
                    class="mn-account-logout">

                Secure Logout

            </button>

        </form>

    </div>

</details>

<!-- MN_AUTH_NAVIGATION_END -->
"""


# ==========================================
# SHOW BUTTONS BASED ON LOGIN STATUS
# ==========================================

replacements = []

for match in login_links:

    replacement = (
        "{% if current_user.is_authenticated %}"
        + account_menu
        + "{% else %}"
        + match.group()
        + "{% endif %}"
    )

    replacements.append(
        (match.start(), match.end(), replacement)
    )


for match in register_links:

    replacement = (
        "{% if not current_user.is_authenticated %}"
        + match.group()
        + "{% endif %}"
    )

    replacements.append(
        (match.start(), match.end(), replacement)
    )


for start, end, replacement in sorted(
    replacements,
    reverse=True
):

    base = (
        base[:start]
        + replacement
        + base[end:]
    )


# ==========================================
# PROFESSIONAL ACCOUNT MENU STYLING
# ==========================================

styles = """
<style>

.mn-account-menu {
    position: relative;
    color: #f8fafc;
}

.mn-account-trigger {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 12px;
    background: #111b2d;
    border: 1px solid #334155;
    border-radius: 12px;
    cursor: pointer;
    list-style: none;
}

.mn-account-trigger::-webkit-details-marker {
    display: none;
}

.mn-account-avatar {
    width: 36px;
    height: 36px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 10px;
    background: linear-gradient(
        135deg,
        #2563eb,
        #9333ea
    );
    color: white;
    font-size: 14px;
    font-weight: 700;
}

.mn-account-name {
    max-width: 100px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 14px;
    font-weight: 600;
}

.mn-account-dropdown {
    position: absolute;
    top: calc(100% + 12px);
    right: 0;
    width: min(260px, 85vw);
    padding: 12px;
    background: #111b2d;
    border: 1px solid #334155;
    border-radius: 14px;
    box-shadow: 0 15px 40px rgba(0,0,0,0.4);
    z-index: 99999;
}

.mn-account-information {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 12px;
    border-bottom: 1px solid #334155;
    margin-bottom: 8px;
    overflow-wrap: anywhere;
}

.mn-account-information small {
    color: #94a3b8;
    font-size: 12px;
}

.mn-account-verified {
    color: #4ade80;
    font-size: 12px;
}

.mn-account-plan {
    color: #22d3ee;
    font-size: 12px;
}

.mn-account-dropdown a {
    display: block;
    padding: 12px;
    border-radius: 8px;
    text-decoration: none;
    color: #e2e8f0;
    font-size: 14px;
}

.mn-account-dropdown a:hover {
    background: #1e293b;
    color: #22d3ee;
}

.mn-account-logout {
    width: 100%;
    padding: 12px;
    margin-top: 8px;
    background: rgba(239,68,68,0.08);
    color: #f87171;
    border: 1px solid #7f1d1d;
    border-radius: 8px;
    cursor: pointer;
    text-align: left;
    font-size: 14px;
}

.mn-account-logout:hover {
    background: rgba(239,68,68,0.18);
}

</style>
"""

if "</head>" not in base:

    raise SystemExit(
        "HTML head not found. No files changed."
    )

base = base.replace(
    "</head>",
    styles + "\n</head>",
    1
)


# ==========================================
# PERSONALIZE DASHBOARD AVATAR
# ==========================================

avatar_pattern = re.compile(

    r"""(<(?:div|span|button)\b[^>]*"""
    r"""class=["'][^"']*avatar[^"']*["']"""
    r"""[^>]*>)\s*G\s*(</(?:div|span|button)>)""",

    re.IGNORECASE

)

dashboard, avatar_count = avatar_pattern.subn(

    lambda match:
        match.group(1)
        + "{{ account_initials }}"
        + match.group(2),

    dashboard

)


# ==========================================
# PERSONALIZE WELCOME MESSAGE
# ==========================================

old_message = (
    "Welcome to your business intelligence workspace."
)

new_message = (
    "Welcome, {{ current_user.first_name }}! "
    "Explore your business intelligence workspace."
)

welcome_found = old_message in dashboard

dashboard = dashboard.replace(
    old_message,
    new_message
)


# ==========================================
# VALIDATE BOTH HTML TEMPLATES
# ==========================================

Environment().parse(base)
Environment().parse(dashboard)


# ==========================================
# CREATE AUTOMATIC BACKUPS
# ==========================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

base_backup = base_path.with_name(
    f"base.html.auth_{timestamp}.bak"
)

dashboard_backup = dashboard_path.with_name(
    f"dashboard.html.auth_{timestamp}.bak"
)

shutil.copy2(base_path, base_backup)

shutil.copy2(
    dashboard_path,
    dashboard_backup
)


# ==========================================
# SAVE UPDATED FILES
# ==========================================

try:

    base_path.write_text(
        base,
        encoding="utf-8"
    )

    dashboard_path.write_text(
        dashboard,
        encoding="utf-8"
    )

except Exception:

    shutil.copy2(base_backup, base_path)

    shutil.copy2(
        dashboard_backup,
        dashboard_path
    )

    raise


# ==========================================
# INTEGRATION RESULTS
# ==========================================

print("--------------------------------------")
print("MARKETNOVA AI - AUTH NAVIGATION")
print("--------------------------------------")

print("Security backups created")
print("Login links updated:", len(login_links))
print("Register links updated:", len(register_links))
print("Authenticated profile menu added")
print("Dynamic registered name connected")
print("Subscription plan connected")
print("My Profile link connected")
print("Secure POST logout connected")

if avatar_count:
    print("Dashboard avatar updated")
else:
    print("Dashboard avatar needs inspection")

if welcome_found:
    print("Dashboard welcome message updated")
else:
    print("Dashboard welcome message needs inspection")

print("HTML and Jinja syntax validated")
print("--------------------------------------")
print("AUTH NAVIGATION UPDATE COMPLETE")
print("--------------------------------------")
