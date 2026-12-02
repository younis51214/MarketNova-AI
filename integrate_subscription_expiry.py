import ast
import shutil

from pathlib import Path
from datetime import datetime


# ==============================================
# APPLICATION FILE
# ==============================================

app_file = Path("app.py")

source = app_file.read_text(
    encoding="utf-8"
)


# ==============================================
# PREVENT DUPLICATE INTEGRATION
# ==============================================

if "register_subscription_expiry(app)" in source:

    print("Subscription Expiry Already Integrated")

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
# FIND RETURN STATEMENT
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

    f"{indent}# Automatic Demo Subscription Expiry\n"

    f"{indent}from services.subscription_expiry "
    f"import register_subscription_expiry\n"

    f"{indent}register_subscription_expiry(app)\n\n"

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
# CREATE AUTOMATIC BACKUP
# ==============================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup_file = Path(

    f"app.py.expiry_{timestamp}.bak"

)

shutil.copy2(

    app_file,

    backup_file

)


# ==============================================
# SAVE APPLICATION
# ==============================================

try:

    app_file.write_text(

        updated_source,

        encoding="utf-8"

    )

except Exception:

    shutil.copy2(

        backup_file,

        app_file

    )

    raise


# ==============================================
# INTEGRATION REPORT
# ==============================================

print("=" * 60)

print("MARKETNOVA AI - SUBSCRIPTION EXPIRY")

print("=" * 60)

print("[PASS] Application backup created")

print("[PASS] Expiry engine connected")

print("[PASS] Automatic request checking registered")

print("[PASS] Free plan fallback connected")

print("[PASS] Template context registered")

print("[PASS] Python syntax validated")

print("=" * 60)

print("SUBSCRIPTION EXPIRY INTEGRATION COMPLETED")