import ast
import shutil
import subprocess
import sys

from pathlib import Path
from datetime import datetime


marker = "MARKETNOVA_AUTOMATIC_HISTORY_V1"

prediction_path = Path("prediction_routes.py")

analytics_path = Path("intelligence_routes.py")

paths = [
    prediction_path,
    analytics_path
]

originals = {

    path: path.read_text(encoding="utf-8")

    for path in paths
}


def integrate_route(
    source,
    route,
    feature,
    dataset_expression=None
):

    if marker in source:

        return source

    tree = ast.parse(source)

    targets = []

    for node in tree.body:

        if not isinstance(node, ast.FunctionDef):

            continue

        for decorator in node.decorator_list:

            if not isinstance(decorator, ast.Call):

                continue

            if not decorator.args:

                continue

            argument = decorator.args[0]

            if (
                isinstance(argument, ast.Constant)
                and argument.value == route
            ):

                targets.append(node)

    if len(targets) != 1:

        raise RuntimeError(
            f"Route not recognized: {route}"
        )

    function = targets[0]

    candidates = []

    for node in ast.walk(function):

        if not isinstance(node, ast.Return):

            continue

        call = node.value

        if not isinstance(call, ast.Call):

            continue

        if not isinstance(call.func, ast.Name):

            continue

        if call.func.id != "jsonify":

            continue

        if len(call.args) != 1 or call.keywords:

            continue

        argument = call.args[0]

        if feature == "predictions":

            if not isinstance(argument, ast.Dict):

                continue

            keys = {

                key.value

                for key in argument.keys

                if isinstance(key, ast.Constant)
            }

            if not {

                "success",
                "prediction",
                "trend"

            }.issubset(keys):

                continue

        else:

            if not isinstance(argument, ast.Name):

                continue

            if argument.id not in (
                "result",
                "analysis"
            ):

                continue

        candidates.append(argument)

    if len(candidates) != 1:

        raise RuntimeError(
            f"Successful response not recognized: {route}"
        )

    argument = candidates[0]

    lines = source.splitlines(keepends=True)

    def position(line, column):

        return (

            sum(
                len(item)
                for item in lines[:line - 1]
            )

            + len(
                lines[line - 1]
                .encode("utf-8")[:column]
                .decode("utf-8")
            )
        )

    start = position(
        argument.lineno,
        argument.col_offset
    )

    end = position(
        argument.end_lineno,
        argument.end_col_offset
    )

    expression = source[start:end]

    replacement = (

        "AutomaticHistoryService.attach_history("

        + repr(feature)

        + ", "

        + expression
    )

    if dataset_expression is not None:

        replacement += (

            ", dataset_id="

            + dataset_expression
        )

    replacement += ")"

    updated = (

        source[:start]

        + replacement

        + source[end:]
    )

    updated += (

        "\n\n"

        f"# {marker}\n"

        "from services.automatic_history_service "

        "import AutomaticHistoryService\n"
    )

    ast.parse(updated)

    return updated


updated_prediction = integrate_route(

    originals[prediction_path],

    "/api/intelligence/forecast",

    "predictions",

    'payload["dataset_id"]'
)


updated_analytics = integrate_route(

    originals[analytics_path],

    "/api/intelligence/analyze",

    "analytics"
)


updates = {

    prediction_path: updated_prediction,

    analytics_path: updated_analytics
}


backup = Path("instance/backups") / (

    "automatic_history_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)

backup.mkdir(
    parents=True,
    exist_ok=False
)


for path in paths:

    shutil.copy2(
        path,
        backup / path.name
    )


try:

    for path, source in updates.items():

        path.write_text(
            source,
            encoding="utf-8"
        )

    subprocess.run(

        [

            sys.executable,

            "-c",

            """
from app import app
from services.automatic_history_service import AutomaticHistoryService

routes = {
    rule.rule
    for rule in app.url_map.iter_rules()
}

assert "/api/intelligence/forecast" in routes
assert "/api/intelligence/analyze" in routes
assert "/analysis-history" in routes

print("[PASS] Forecast API registered.")
print("[PASS] Analytics API registered.")
print("[PASS] History dashboard registered.")
"""
        ],

        check=True
    )

except Exception:

    for path in paths:

        shutil.copy2(
            backup / path.name,
            path
        )

    print("[ROLLBACK] Original files restored.")

    raise


print("[PASS] Automatic forecast saving integrated.")

print("[PASS] Automatic analytics saving integrated.")

print("Backup:", backup)

print("AUTOMATIC HISTORY INTEGRATION COMPLETED")