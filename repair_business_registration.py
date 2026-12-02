import ast
import shutil
import subprocess
import sys

from pathlib import Path
from datetime import datetime

from app import app


path = Path("app.py")

source = path.read_text(encoding="utf-8")


if "business_intelligence" in app.blueprints:

    print("[PASS] Business blueprint already registered.")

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

indent = " " * target.col_offset


integration = (

    f"{indent}# MARKETNOVA_BUSINESS_REGISTRATION_REPAIR\n"

    f"{indent}from business_intelligence_routes import business_bp\n"

    f"{indent}app.register_blueprint(business_bp)\n\n"
)


lines = source.splitlines(keepends=True)

lines.insert(
    target.lineno - 1,
    integration
)

updated = "".join(lines)

ast.parse(updated)


backup = Path("instance/backups") / (

    "business_registration_repair_"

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

assert "business_intelligence" in app.blueprints

adapter = app.url_map.bind("localhost")

adapter.match("/business-health", method="GET")

adapter.match("/revenue-leakage", method="GET")

adapter.match(
    "/api/business-intelligence/business-health",
    method="POST"
)

adapter.match(
    "/api/business-intelligence/revenue-leakage",
    method="POST"
)

app.jinja_env.get_template(
    "modules/business_intelligence.html"
)

print("[PASS] Business blueprint registered.")
print("[PASS] Business Health page registered.")
print("[PASS] Revenue Leakage page registered.")
print("[PASS] Both Business Intelligence APIs registered.")
print("[PASS] Business Intelligence template validated.")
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


print("[PASS] Business registration repair completed.")

print("Backup:", backup)