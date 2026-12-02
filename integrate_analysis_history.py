import ast
import shutil
import subprocess
import sys

from pathlib import Path
from datetime import datetime


path = Path("app.py")

source = path.read_text(encoding="utf-8")

marker = "MARKETNOVA_ANALYSIS_HISTORY_V1"

if marker in source:

    print("[PASS] History integration already present.")

    raise SystemExit(0)


tree = ast.parse(source)

factories = [

    node

    for node in tree.body

    if isinstance(node, ast.FunctionDef)

    and node.name == "create_app"
]

if len(factories) != 1:

    raise RuntimeError(
        "Application factory not recognized."
    )

factory = factories[0]

returns = [

    node

    for node in factory.body

    if isinstance(node, ast.Return)

    and isinstance(node.value, ast.Name)

    and node.value.id == "app"
]

if len(returns) != 1:

    raise RuntimeError(
        "Application return location not recognized."
    )

target = returns[0]

lines = source.splitlines(keepends=True)

indent = " " * target.col_offset

integration = (

    f"{indent}# {marker}\n"

    f"{indent}from analysis_history_routes import history_bp\n"

    f"{indent}app.register_blueprint(history_bp)\n\n"
)

lines.insert(
    target.lineno - 1,
    integration
)

updated = "".join(lines)

ast.parse(updated)

backup = Path("instance/backups") / (

    "history_integration_"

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

    verification = """

from app import app

routes = {
    rule.rule
    for rule in app.url_map.iter_rules()
}

assert "/analysis-history" in routes

assert "/api/analysis-history" in routes

assert "/api/analysis-history/<uuid:public_id>" in routes

app.jinja_env.get_template(
    "modules/analysis_history.html"
)

print("[PASS] History routes registered.")

print("[PASS] History template validated.")

"""

    subprocess.run(

        [sys.executable, "-c", verification],

        check=True
    )

except Exception:

    shutil.copy2(
        backup / "app.py",
        path
    )

    print("[ROLLBACK] Original app.py restored.")

    raise


print("[PASS] Analysis History integration completed.")

print("Backup:", backup)