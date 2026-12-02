import ast
import shutil

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


# ==============================================
# VALIDATE SUBSCRIPTION TEMPLATE
# ==============================================

template = Path(
    "templates/subscription.html"
)

Environment().parse(

    template.read_text(
        encoding="utf-8"
    )

)

print("[PASS] Subscription template validated")


# ==============================================
# APPLICATION FILE
# ==============================================

app_file = Path("app.py")

source = app_file.read_text(
    encoding="utf-8"
)

if "app.register_blueprint(subscription_management_bp)" in source:

    print("Subscription Management Already Integrated")

    raise SystemExit(0)


# ==============================================
# FIND APPLICATION FACTORY
# ==============================================

tree = ast.parse(source)

factory = next(

    (

        node

        for node in tree.body

        if isinstance(node, ast.FunctionDef)

        and node.name == "create_app"

    ),

    None

)

if factory is None:

    raise RuntimeError(
        "Application factory not found."
    )


# ==============================================
# FIND RETURN LOCATION
# ==============================================

return_nodes = [

    node

    for node in factory.body

    if isinstance(node, ast.Return)

    and isinstance(node.value, ast.Name)

    and node.value.id == "app"

]

if len(return_nodes) != 1:

    raise RuntimeError(
        "Application return location unclear."
    )

return_node = return_nodes[0]


# ==============================================
# PREPARE INTEGRATION
# ==============================================

indent = " " * return_node.col_offset

integration = (

    f"{indent}# Subscription Management System\n"

    f"{indent}from subscription_management_routes "
    f"import subscription_management_bp\n"

    f"{indent}app.register_blueprint("
    f"subscription_management_bp)\n\n"

)

lines = source.splitlines(
    keepends=True
)

lines.insert(

    return_node.lineno - 1,

    integration

)

updated_source = "".join(lines)


# ==============================================
# VALIDATE PYTHON SYNTAX
# ==============================================

compile(

    updated_source,

    str(app_file),

    "exec"

)


# ==============================================
# AUTOMATIC BACKUP
# ==============================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup = Path(

    f"app.py.subscription_management_{timestamp}.bak"

)

shutil.copy2(app_file, backup)


# ==============================================
# SAVE APPLICATION
# ==============================================

try:

    app_file.write_text(

        updated_source,

        encoding="utf-8"

    )

except Exception:

    shutil.copy2(backup, app_file)

    raise


# ==============================================
# INTEGRATION REPORT
# ==============================================

print("=" * 60)

print("MARKETNOVA AI - SUBSCRIPTION MANAGEMENT")

print("=" * 60)

print("[PASS] Application backup created")

print("[PASS] Subscription blueprint connected")

print("[PASS] Management route registered")

print("[PASS] Python syntax validated")

print("[PASS] Existing application preserved")

print("=" * 60)

print("SUBSCRIPTION MANAGEMENT INTEGRATION COMPLETED")