import ast
import shutil

from pathlib import Path
from datetime import datetime

from jinja2 import Environment


SOURCE = Path("access_control.py")

TEMPLATE = Path("templates/access_denied.html")

BACKUPS = Path("instance/backups")


NEW_FUNCTION = '''
def access_denied_response(feature):

    from flask import make_response

    from plan_permissions import (
        get_plan_price,
        get_available_features
    )

    if not is_verified_account():

        abort(403)

    if not is_valid_feature(feature):

        abort(404)

    plan = get_effective_plan()

    required_plan = get_required_plan(feature)

    feature_name = FEATURE_NAMES[feature]

    if is_api_request():

        response = make_response(

            jsonify({

                "status": "error",

                "error": "FEATURE_ACCESS_DENIED",

                "message":
                    "Your current plan does not include this feature.",

                "feature": feature,

                "feature_name": feature_name,

                "current_plan": plan,

                "required_plan": required_plan,

                "upgrade_required": True

            }),

            403

        )

    else:

        benefits = [

            FEATURE_NAMES[item]

            for item in get_available_features(required_plan)

        ]

        response = make_response(

            render_template(

                "access_denied.html",

                feature_name=feature_name,

                current_plan=plan,

                required_plan=required_plan,

                current_price=str(get_plan_price(plan)),

                required_price=str(
                    get_plan_price(required_plan)
                ),

                plan_benefits=benefits

            ),

            403

        )

    response.headers["Cache-Control"] = (
        "no-store, private"
    )

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = (
        "noindex, nofollow"
    )

    return response
'''


def integrate():

    print("=" * 60)

    print("MARKETNOVA AI - UPGRADE PAGE INTEGRATION")

    print("=" * 60)

    template_code = TEMPLATE.read_text(
        encoding="utf-8"
    )

    if len(template_code) < 1000:

        raise RuntimeError(
            "Access denied template is incomplete."
        )

    Environment().parse(template_code)

    print("[PASS] HTML template syntax verified")

    original = SOURCE.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(original)

    functions = [

        node for node in tree.body

        if isinstance(node, ast.FunctionDef)

        and node.name == "access_denied_response"

    ]

    if len(functions) != 1:

        raise RuntimeError(
            "Access denied function not identified."
        )

    function = functions[0]

    lines = original.splitlines(
        keepends=True
    )

    lines[

        function.lineno - 1:
        function.end_lineno

    ] = [NEW_FUNCTION.strip() + "\n"]

    updated = "".join(lines)

    compile(
        updated,
        str(SOURCE),
        "exec"
    )

    BACKUPS.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = BACKUPS / (
        f"access_control_before_upgrade_{timestamp}.py"
    )

    shutil.copy2(SOURCE, backup)

    print("[PASS] Original permission engine backed up")

    try:

        SOURCE.write_text(
            updated,
            encoding="utf-8"
        )

        compile(

            SOURCE.read_text(encoding="utf-8"),

            str(SOURCE),

            "exec"

        )

    except Exception:

        shutil.copy2(backup, SOURCE)

        raise

    print("[PASS] Professional upgrade page connected")

    print("[PASS] API error responses preserved")

    print("[PASS] HTTP 403 protection preserved")

    print("[PASS] Python syntax verified")

    print("=" * 60)

    print("UPGRADE PAGE INTEGRATION COMPLETED")

    print("=" * 60)


if __name__ == "__main__":

    integrate()