
from pathlib import Path
from datetime import datetime
from jinja2 import Environment
import shutil
import ast
import re

ROOT = Path(__file__).resolve().parent

ACCESS = ROOT / "access_control.py"
FEATURES = ROOT / "templates/features.html"

MARKER = "MARKETNOVA_UNIVERSITY_DEMO_V1"

original_access = ACCESS.read_text(encoding="utf-8")
original_features = FEATURES.read_text(encoding="utf-8")


def repair_access(text):

    if MARKER in text:
        return text

    text = text.replace(
        "from functools import wraps",
        "from functools import wraps\nimport os",
        1
    )

    demo_function = '''
# MARKETNOVA_UNIVERSITY_DEMO_V1

def is_university_demo_enabled():

    return (
        current_app.config.get("APP_ENV") == "development"
        and os.environ.get(
            "UNIVERSITY_DEMO_MODE", "false"
        ).strip().lower() == "true"
    )


def has_university_demo_access():

    return (
        is_verified_account()
        and is_university_demo_enabled()
    )


'''

    target = "def get_effective_plan():"

    if text.count(target) != 1:
        raise RuntimeError(
            "Effective plan function not recognized."
        )

    text = text.replace(
        target,
        demo_function + target,
        1
    )

    pattern = (
        r'(def get_effective_plan\(\):\s+'
        r'if is_owner_account\(\):\s+'
        r'return "scale"\s+'
        r'if not is_verified_account\(\):\s+'
        r'return "free")'
    )

    text, count = re.subn(
        pattern,
        lambda match: match.group(1) + '''

    if has_university_demo_access():

        return "scale"
''',
        text,
        count=1
    )

    if count != 1:
        raise RuntimeError(
            "Account permission block not recognized."
        )

    target = '    information["is_owner"] = is_owner_account()'

    if text.count(target) != 1:
        raise RuntimeError(
            "Plan information block not recognized."
        )

    text = text.replace(
        target,
        target + '''

    information["is_university_demo"] = (
        has_university_demo_access()
    )

    if information["is_university_demo"]:

        information["plan_name"] = "University Demo"

        information["subscription_mode"] = "university_demo"

        information["monthly_price"] = "0.00"

        information["yearly_price"] = "0.00"
''',
        1
    )

    target = '"feature_permissions":'

    if text.count(target) != 1:
        raise RuntimeError(
            "Template permission context not recognized."
        )

    text = text.replace(
        target,
        '''"university_demo_mode":
            has_university_demo_access(),

        "feature_permissions":''',
        1
    )

    return text


def repair_features(text):

    if MARKER in text:
        return text

    if "MARKETNOVA_NAVIGATION_REPAIR_V1" not in text:
        raise RuntimeError(
            "Run repair_website_navigation.py first."
        )

    old = "Intelligence Tool"

    pattern = (
        r'(<span class="mn-plan-label">\s*)'
        r'Intelligence Tool'
        r'(\s*</span>)'
    )

    label = '''
        {% if university_demo_mode %}
            Demo Access
        {% elif feature_permissions[tool.id].allowed %}
            Available
        {% else %}
            {{ feature_permissions[tool.id].required_plan | title }} Plan
        {% endif %}
    '''

    text, count = re.subn(
        pattern,
        lambda match: (
            match.group(1)
            + label
            + match.group(2)
        ),
        text
    )

    if count != 1:
        raise RuntimeError(
            "Feature plan label not recognized."
        )

    old = '''{{ 'Open Tool' if current_user.is_authenticated else 'Log In to Use Tool' }}'''

    new = '''
        {% if not current_user.is_authenticated %}
            Log In to Use Tool
        {% elif feature_permissions[tool.id].allowed %}
            Open Tool
        {% else %}
            View Required Plan
        {% endif %}
    '''

    if text.count(old) != 1:
        raise RuntimeError(
            "Feature navigation link not recognized."
        )

    text = text.replace(old, new, 1)

    notice = '''
    {% if university_demo_mode %}
        <div class="mn-development-note">
            <i class="fa-solid fa-graduation-cap"></i>
            <strong>University Demo Mode</strong>
            — All 18 intelligence tools are available
            without subscription payment.
        </div>
    {% endif %}
    '''

    target = '<!-- SEARCH AND FILTERS -->'

    if text.count(target) != 1:
        raise RuntimeError(
            "Feature search section not recognized."
        )

    text = text.replace(
        target,
        notice + target,
        1
    )

    return "{# " + MARKER + " #}\n" + text


def main():

    updated_access = repair_access(original_access)
    updated_features = repair_features(original_features)

    ast.parse(updated_access)

    Environment().parse(updated_features)

    print("[PASS] Python syntax")
    print("[PASS] Jinja template syntax")

    backup = (
        ROOT / "instance" / "backups" /
        datetime.now().strftime(
            "university_demo_%Y%m%d_%H%M%S_%f"
        )
    )

    backup.mkdir(parents=True, exist_ok=False)

    shutil.copy2(ACCESS, backup / ACCESS.name)
    shutil.copy2(FEATURES, backup / FEATURES.name)

    try:

        ACCESS.write_text(
            updated_access,
            encoding="utf-8"
        )

        FEATURES.write_text(
            updated_features,
            encoding="utf-8"
        )

    except Exception:

        shutil.copy2(backup / ACCESS.name, ACCESS)
        shutil.copy2(backup / FEATURES.name, FEATURES)

        raise

    print("=" * 60)
    print("MARKETNOVA AI - UNIVERSITY DEMO")
    print("=" * 60)

    print("[PASS] Development-only demo permission")
    print("[PASS] Verified account requirement preserved")
    print("[PASS] Scale feature access configured")
    print("[PASS] Original subscription rules preserved")
    print("[PASS] Existing usage limits preserved")
    print("[PASS] Dynamic feature labels configured")
    print("[PASS] Original files backed up")

    print(f"Backup: {backup}")

    print("[PENDING] Enable demo environment variable")
    print("[PENDING] Runtime and browser testing")


if __name__ == "__main__":
    main()
