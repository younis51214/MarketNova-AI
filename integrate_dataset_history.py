import ast
import shutil
import subprocess
import sys

from pathlib import Path
from datetime import datetime


path = Path("dataset_routes.py")

source = path.read_text(encoding="utf-8")

marker = "MARKETNOVA_DATASET_HISTORY_V1"


if marker in source:

    print("[PASS] Dataset history already integrated.")

    raise SystemExit(0)


integration = '''

# MARKETNOVA_DATASET_HISTORY_V1

from services.dataset_history_service import (
    DatasetHistoryService
)


@dataset_bp.after_request
def save_dataset_analysis_history(response):

    if request.endpoint != "dataset.dataset_analysis":

        return response

    if request.method != "POST":

        return response

    if response.status_code != 200:

        return response

    if not response.is_json:

        return response

    if not eligible_user():

        return response

    try:

        result = response.get_json(silent=True)

        if not isinstance(result, dict):

            return response

        if result.get("success") is not True:

            return response

        if "history" in result:

            return response

        dataset_id = (
            request.view_args or {}
        ).get("public_id")

        if not isinstance(dataset_id, str):

            return response

        updated = DatasetHistoryService.attach_history(

            result=result,

            dataset_id=dataset_id
        )

        response.set_data(
            current_app.json.dumps(updated)
        )

    except Exception:

        db.session.rollback()

        current_app.logger.warning(
            "Dataset history integration failed."
        )

        if isinstance(result, dict):

            result["history"] = {

                "saved": False,

                "message":
                    "Analysis completed, but history could not be saved."
            }

            response.set_data(
                current_app.json.dumps(result)
            )

    return response

'''


# Initialize result before the exception handler can use it.

integration = integration.replace(

    "    try:\n\n        result = response",

    "    result = None\n\n    try:\n\n        result = response"
)


updated = source + "\n" + integration

ast.parse(updated)


backup = Path("instance/backups") / (

    "dataset_history_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)


backup.mkdir(
    parents=True,
    exist_ok=False
)


shutil.copy2(
    path,
    backup / path.name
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

adapter = app.url_map.bind("localhost")

endpoint, arguments = adapter.match(

    "/api/datasets/test-id/analysis",

    method="POST"
)

assert endpoint == "dataset.dataset_analysis"

assert any(

    getattr(fn, "__name__", "")

    == "save_dataset_analysis_history"

    for fn in app.after_request_funcs.get("dataset", [])
)

print("[PASS] Dataset analysis route verified.")

print("[PASS] Dataset history hook registered.")

print("[PASS] Existing dataset blueprint preserved.")
"""
        ],

        check=True
    )

except Exception:

    shutil.copy2(
        backup / path.name,
        path
    )

    print("[ROLLBACK] Original dataset routes restored.")

    raise


print("=" * 60)

print("DATASET HISTORY INTEGRATION COMPLETED")

print("Backup:", backup)

print("=" * 60)