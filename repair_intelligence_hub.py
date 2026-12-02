import ast
import shutil
import subprocess
import sys

from pathlib import Path
from datetime import datetime


path = Path("intelligence_hub_routes.py")

source = path.read_text(encoding="utf-8")

tree = ast.parse(source)


corrections = {

    "health-score": "/business-health",

    "revenue-leakage": "/revenue-leakage"
}


lines = source.splitlines(keepends=True)

offsets = [0]

for line in lines:

    offsets.append(
        offsets[-1] + len(line.encode("utf-8"))
    )


changes = []

found = set()


for node in ast.walk(tree):

    if not isinstance(node, ast.Tuple):

        continue

    if len(node.elts) != 7:

        continue

    first = node.elts[0]

    if not isinstance(first, ast.Constant):

        continue

    feature = first.value

    if feature not in corrections:

        continue

    if feature in found:

        raise RuntimeError(
            "Duplicate tool configuration."
        )

    found.add(feature)

    route = node.elts[5]

    if not isinstance(route, ast.Constant):

        raise RuntimeError(
            "Unexpected route configuration."
        )

    start = (
        offsets[route.lineno - 1]
        + route.col_offset
    )

    end = (
        offsets[route.end_lineno - 1]
        + route.end_col_offset
    )

    changes.append(
        (
            start,
            end,
            repr(corrections[feature]).encode("utf-8")
        )
    )


if found != set(corrections):

    raise RuntimeError(
        "Required intelligence tools not found."
    )


updated = source.encode("utf-8")


for start, end, replacement in sorted(
    changes,
    reverse=True
):

    updated = (
        updated[:start]
        + replacement
        + updated[end:]
    )


updated = updated.decode("utf-8")

ast.parse(updated)


backup = Path("instance/backups") / (

    "intelligence_hub_repair_"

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
from intelligence_hub_routes import TOOLS

expected = {
    "health-score": "/business-health",
    "revenue-leakage": "/revenue-leakage"
}

registered = {
    rule.rule
    for rule in app.url_map.iter_rules()
    if "GET" in rule.methods
}

catalog = {
    tool[0]: tool[5]
    for tool in TOOLS
}

assert len(TOOLS) == 18

client = app.test_client()

for feature, route in expected.items():

    assert catalog.get(feature) == route

    assert route in registered

    response = client.get(route)

    assert response.status_code in (
        302, 401, 403
    )

    print("[PASS]", feature, route)
    print("[PASS] Guest access protected.")

app.jinja_env.get_template(
    "modules/intelligence_hub.html"
)

print("[PASS] All 18 catalog entries preserved.")
print("[PASS] Intelligence Hub template validated.")
"""
        ],

        check=True
    )

except Exception:

    shutil.copy2(
        backup / path.name,
        path
    )

    print("[ROLLBACK] Original catalog restored.")

    raise


print("=" * 60)

print("INTELLIGENCE HUB REPAIR COMPLETED")

print("Backup:", backup)

print("=" * 60)