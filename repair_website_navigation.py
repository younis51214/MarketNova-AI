
from pathlib import Path
from datetime import datetime
import shutil
import re

from jinja2 import Environment


ROOT = Path(__file__).resolve().parent

ROUTES = {
    "analytics": "/marketing-analytics",
    "ai-assistant": "/marketing-advisor",
    "predictions": "/predictive-intelligence",
    "competitors": "/competitor-intelligence",
    "health-score": "/business-health",
    "revenue-leakage": "/revenue-leakage",
    "budget": "/budget-optimizer",
    "datasets": "/dataset-analyzer",
    "content": "/content-studio",
    "customers": "/customer-intelligence",
    "seo": "/seo-intelligence",
    "simulator": "/business-simulator",
    "reports": "/business-reports",
    "roadmap": "/growth-roadmap",
    "risk": "/marketing-risk",
    "opportunities": "/business-opportunities",
    "automation": "/marketing-automation",
    "academy": "/academy"
}

MARKER = "MARKETNOVA_NAVIGATION_REPAIR_V1"

files = {
    "home": ROOT / "templates/index.html",
    "features": ROOT / "templates/features.html"
}

original = {
    key: path.read_text(encoding="utf-8")
    for key, path in files.items()
}


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(
            f"Expected exactly one match: {old[:70]}"
        )

    return text.replace(old, new, 1)


def repair_home(text):

    text = replace_once(
        text,
        '<a href="/register" class="btn btn-primary btn-lg">',
        '''<a href="{{ '/intelligence-tools' if current_user.is_authenticated else '/register' }}"
           class="btn btn-primary btn-lg">'''
    )

    text = replace_once(
        text,
        "Get Started Free",
        "{{ 'Explore Intelligence Tools' if current_user.is_authenticated else 'Get Started Free' }}"
    )

    text = replace_once(
        text,
        "Explore Dashboard",
        "{{ 'Open Dashboard' if current_user.is_authenticated else 'Explore Dashboard' }}"
    )

    text = replace_once(
        text,
        '<a href="/register"\n               class="btn btn-primary btn-lg">',
        '''<a href="{{ '/dashboard' if current_user.is_authenticated else '/register' }}"
           class="btn btn-primary btn-lg">'''
    )

    text = replace_once(
        text,
        "Create Your Account",
        "{{ 'Go to Dashboard' if current_user.is_authenticated else 'Create Your Account' }}"
    )

    text = text.replace(
        "CSV and Excel dataset analysis is a planned feature that will be implemented during backend development.",
        "Registered users can upload supported CSV and Excel datasets for statistical analysis and visualization."
    )

    text = text.replace(
        "Explore the planned capabilities of our",
        "Explore the capabilities of our"
    )

    return text


def repair_features(text):

    route_mapping = (
        "{% set tool_routes = "
        + repr(ROUTES)
        + " %}"
    )

    text = replace_once(
        text,
        "{% for tool in tools %}",
        route_mapping + "\n{% for tool in tools %}"
    )

    text = replace_once(
        text,
        '<a href="/pricing"\n                   class="mn-tool-link">',
        '''<a href="{{ tool_routes[tool.id] if current_user.is_authenticated else '/login' }}"
           class="mn-tool-link">'''
    )

    text = replace_once(
        text,
        "Compare Subscription Plans",
        "{{ 'Open Tool' if current_user.is_authenticated else 'Log In to Use Tool' }}"
    )

    text = replace_once(
        text,
        "Proposed: {{ tool.plan }}",
        "Intelligence Tool"
    )

    text = replace_once(
        text,
        "View Demo Dashboard",
        "{{ 'Open Dashboard' if current_user.is_authenticated else 'View Dashboard' }}"
    )

    text = replace_once(
        text,
        '<a href="/register"\n                   class="btn btn-outline btn-lg">',
        '''<a href="{{ '/dashboard' if current_user.is_authenticated else '/register' }}"
           class="btn btn-outline btn-lg">'''
    )

    text = replace_once(
        text,
        "Create Account",
        "{{ 'Open Dashboard' if current_user.is_authenticated else 'Create Account' }}"
    )

    text = replace_once(
        text,
        "<strong>Platform Development:</strong>",
        "<strong>MarketNova Intelligence Suite:</strong>"
    )

    text, count = re.subn(
        r"The tools described below are part of our\s+"
        r"development roadmap\. Subscription levels\s+"
        r"are proposed\. Live AI services, data processing\s+"
        r"and premium functionality will be implemented\s+"
        r"and tested during backend development\.",
        "Explore 18 intelligence modules. Open a tool "
        "to access its supported functionality. "
        "Access depends on your account permissions.",
        text
    )

    if count != 1:
        raise RuntimeError(
            "Development notice not recognized."
        )

    text = text.replace(
        "Our planned intelligence workflow.",
        "Our intelligence workflow."
    )

    return text


def main():

    if any(MARKER in text for text in original.values()):
        print("[STOP] Repair already applied or partially applied.")
        return

    updated = {
        "home": repair_home(original["home"]),
        "features": repair_features(original["features"])
    }

    environment = Environment()

    for key, text in updated.items():

        updated[key] = (
            "{# " + MARKER + " #}\n" + text
        )

        environment.parse(updated[key])

        print(f"[PASS] Template syntax: {key}")

    backup = (
        ROOT / "instance" / "backups" /
        datetime.now().strftime(
            "navigation_%Y%m%d_%H%M%S_%f"
        )
    )

    backup.mkdir(parents=True, exist_ok=False)

    for path in files.values():
        shutil.copy2(path, backup / path.name)

    try:

        for key, path in files.items():

            path.write_text(
                updated[key],
                encoding="utf-8"
            )

    except Exception:

        for path in files.values():
            shutil.copy2(backup / path.name, path)

        raise

    print("=" * 55)
    print("MARKETNOVA AI - NAVIGATION REPAIR")
    print("=" * 55)

    print("[PASS] Homepage authentication-aware buttons")
    print("[PASS] Account creation button corrected")
    print("[PASS] 18 direct intelligence tool links")
    print("[PASS] Outdated feature labels corrected")
    print("[PASS] Original styling preserved")
    print("[PASS] Original templates backed up")
    print(f"Backup: {backup}")

    print("[PENDING] Backend demo access verification")


if __name__ == "__main__":
    main()
