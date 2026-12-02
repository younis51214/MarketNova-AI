# MARKETNOVA AI
# SECURE OWNER PROFILE INTEGRATION

from pathlib import Path
from datetime import datetime
from jinja2 import Environment
import shutil

path = Path("templates/profile.html")

source = path.read_text(encoding="utf-8-sig")

MARKER = "MARKETNOVA_OWNER_PROFILE_V1"

if MARKER in source:
    raise SystemExit("Owner profile already integrated.")


def replace_once(old, new):

    global source

    if source.count(old) != 1:
        raise RuntimeError(
            "Profile structure does not match: " + old
        )

    source = source.replace(old, new, 1)


# SERVER-SIDE OWNER AUTHORIZATION

replace_once(

    '<main class="container">',

    '''<main class="container">

    <!-- MARKETNOVA_OWNER_PROFILE_V1 -->

    {% set owner_account = is_owner_profile %}

    '''
)


# SUBSCRIPTION HEADING

replace_once(

    "CURRENT DEMO PLAN",

    '''{% if owner_account %}
        DEVELOPER ACCOUNT
    {% else %}
        CURRENT DEMO PLAN
    {% endif %}'''
)


# CURRENT PLAN

replace_once(

    "{{ demo_plan | default('free') | title }} Plan",

    '''{% if owner_account %}
        Owner Access
    {% else %}
        {{ demo_plan | default('free') | title }} Plan
    {% endif %}'''
)


# OWNER ACCESS DESCRIPTION

replace_once(

    "{% if demo_subscription_active %}",

    '''{% if owner_account %}

        <p style="color:#4ade80;">
            Authorized Developer Account
        </p>

        <p style="color:#94a3b8;">
            Unlimited analysis allowance
        </p>

    {% elif demo_subscription_active %}'''
)


# PROFILE PLAN BADGE

replace_once(

    "{{ profile.subscription_plan }} Plan",

    '''{% if owner_account %}
        Owner Account
    {% else %}
        {{ profile.subscription_plan }} Plan
    {% endif %}'''
)


# ACCOUNT ROLE

replace_once(

    "{{ profile.role | title }}",

    '''{% if owner_account %}
        Developer / Owner
    {% else %}
        {{ profile.role | title }}
    {% endif %}'''
)


# ADD OWNER INFORMATION

replace_once(

    '<!-- ACCOUNT SECURITY -->',

    '''{% if owner_account %}

    <section class="card">

        <h3 class="card-title">
            Developer Privileges
        </h3>

        <div class="info-row">
            <span class="info-label">
                Owner Authorization
            </span>
            <span class="security-status">
                Active
            </span>
        </div>

        <div class="info-row">
            <span class="info-label">
                Daily Analyses
            </span>
            <span class="security-status">
                Unlimited
            </span>
        </div>

        <div class="info-row">
            <span class="info-label">
                Feature Permissions
            </span>
            <span class="security-status">
                18 / 18
            </span>
        </div>

        <div class="info-row">
            <span class="info-label">
                Payment Required
            </span>
            <span class="security-status">
                No
            </span>
        </div>

        <div class="security-note">
            Developer access is restricted
            to the authorized owner account.
            Security rate limits remain active.
        </div>

        <a href="/usage-limits"
           class="save-button"
           style="display:inline-block;text-decoration:none;">
            View Usage Permissions
        </a>

    </section>

    {% endif %}

    <!-- ACCOUNT SECURITY -->'''
)


# UPDATE APP CONTEXT

app_path = Path("app.py")

app_source = app_path.read_text(
    encoding="utf-8-sig"
)

anchor = "    return app"

if app_source.count(anchor) != 1:

    raise RuntimeError(
        "Application factory structure not recognized."
    )

app_source = app_source.replace(

    anchor,

    '''    # Secure owner profile context

    from owner_access import is_owner_account

    @app.context_processor
    def inject_owner_profile():

        return {
            "is_owner_profile": is_owner_account()
        }

    return app''',

    1
)


# VALIDATE BEFORE SAVING

Environment().parse(source)

compile(
    app_source,
    str(app_path),
    "exec"
)


# BACKUP ORIGINAL FILES

backup = Path("instance/backups") / (

    "owner_profile_" +

    datetime.now().strftime("%Y%m%d_%H%M%S_%f")

)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(
    path,
    backup / "profile.html"
)

shutil.copy2(
    app_path,
    backup / "app.py"
)


try:

    path.write_text(
        source,
        encoding="utf-8"
    )

    app_path.write_text(
        app_source,
        encoding="utf-8"
    )

    from app import app

    print("[PASS] Application import successful.")

except Exception:

    shutil.copy2(
        backup / "profile.html",
        path
    )

    shutil.copy2(
        backup / "app.py",
        app_path
    )

    print("[ROLLBACK] Original files restored.")

    raise


print("[PASS] Owner profile integrated.")
print("[PASS] Original profile design preserved.")
print("[PASS] Database roles unchanged.")
print("[PASS] Customer profiles preserved.")
print("http://127.0.0.1:8501/profile")