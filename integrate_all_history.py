import ast
import shutil
import subprocess
import sys

from pathlib import Path
from datetime import datetime


path = Path("app.py")

source = path.read_text(encoding="utf-8")

marker = "MARKETNOVA_CENTRAL_HISTORY_V1"


if marker in source:

    print("[PASS] Central history already integrated.")

    raise SystemExit(0)


tree = ast.parse(source)

factories = [

    node for node in tree.body

    if isinstance(node, ast.FunctionDef)

    and node.name == "create_app"
]


if len(factories) != 1:

    raise RuntimeError(
        "Application factory not recognized."
    )


returns = [

    node for node in factories[0].body

    if isinstance(node, ast.Return)

    and isinstance(node.value, ast.Name)

    and node.value.id == "app"
]


if len(returns) != 1:

    raise RuntimeError(
        "Application return location not recognized."
    )


target = returns[0]


integration = '''
    # MARKETNOVA_CENTRAL_HISTORY_V1

    from flask import request as history_request

    from flask_login import current_user as history_user

    from services.history_integration import HistoryIntegration

    @app.after_request
    def save_central_analysis_history(response):

        if history_request.method != "POST":

            return response

        if response.status_code != 200:

            return response

        if not response.is_json:

            return response

        if not history_user.is_authenticated:

            return response

        feature = HistoryIntegration.resolve_feature(
            history_request.path
        )

        if feature is None:

            return response

        try:

            result = response.get_json(silent=True)

            if not isinstance(result, dict):

                return response

            if result.get("success") is not True:

                return response

            if "history" in result:

                return response

            updated = HistoryIntegration.process_result(
                feature,
                result
            )

            response.set_data(
                app.json.dumps(updated)
            )

            response.headers["Cache-Control"] = (
                "no-store, private"
            )

        except Exception:

            app.logger.warning(
                "Central history integration failed."
            )

        return response

'''


if target.col_offset != 4:

    raise RuntimeError(
        "Unexpected application factory indentation."
    )


lines = source.splitlines(keepends=True)

lines.insert(
    target.lineno - 1,
    integration
)

updated = "".join(lines)

ast.parse(updated)


backup = Path("instance/backups") / (

    "central_history_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)

backup.mkdir(
    parents=True,
    exist_ok=False
)

shutil.copy2(
    path,
    backup / "app.py"
)


try:

    path.write_text(
        updated,
        encoding="utf-8"
    )

    subprocess.run(

        [

            sys.executable,

            "-c",

            """
from app import app
from services.history_integration import HistoryIntegration

adapter = HistoryIntegration

for path, feature in adapter.FEATURE_ROUTES.items():

    try:

        app.url_map.bind("localhost").match(
            path,
            method="POST"
        )

        print("[PASS]", feature, path)

    except Exception:

        raise RuntimeError(
            "Route unavailable: " + path
        )

assert any(
    getattr(fn, "__name__", "") == "save_central_analysis_history"
    for fn in app.after_request_funcs.get(None, [])
)

print("[PASS] Central history hook registered.")
"""
        ],

        check=True
    )

except Exception:

    shutil.copy2(
        backup / "app.py",
        path
    )

    print("[ROLLBACK] Original app.py restored.")

    raise


print("[PASS] Central history integration completed.")

print("Backup:", backup)