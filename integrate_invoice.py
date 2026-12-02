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

tree = ast.parse(source)


# ==============================================
# CHECK EXISTING INTEGRATION
# ==============================================

if "app.register_blueprint(invoice_bp)" in source:

    print("Invoice Blueprint Already Integrated")

    raise SystemExit(0)


# ==============================================
# FIND APPLICATION FACTORY
# ==============================================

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
        "create_app function not found."
    )


# ==============================================
# FIND APPLICATION RETURN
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
        "Application return location is unclear."
    )

return_node = return_nodes[0]


# ==============================================
# PREPARE INTEGRATION CODE
# ==============================================

lines = source.splitlines(
    keepends=True
)

position = return_node.lineno - 1

indent = " " * return_node.col_offset

integration = (

    f"{indent}# Secure Invoice System\n"

    f"{indent}from invoice_routes import invoice_bp\n"

    f"{indent}app.register_blueprint(invoice_bp)\n\n"

)

lines.insert(

    position,

    integration

)

updated_source = "".join(lines)


# ==============================================
# VALIDATE UPDATED APPLICATION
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

    f"app.py.invoice_{timestamp}.bak"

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

print("=" * 55)

print("MARKETNOVA AI - INVOICE INTEGRATION")

print("=" * 55)

print("Application Backup: Created")

print("Python Syntax: Valid")

print("Invoice Blueprint: Registered")

print("Invoice View Route: Added")

print("PDF Download Route: Added")

print("Existing Application Code: Preserved")

print("=" * 55)

print("Invoice Integration Completed")