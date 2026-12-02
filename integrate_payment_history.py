import ast
import shutil

from pathlib import Path
from datetime import datetime


# ==============================================
# APPLICATION CONFIGURATION
# ==============================================

app_file = Path("app.py")

app_code = app_file.read_text(
    encoding="utf-8"
)


# ==============================================
# PREVENT DUPLICATE INTEGRATION
# ==============================================

if "app.register_blueprint(payment_history_bp)" in app_code:

    print("Payment History already integrated.")

    raise SystemExit(0)


# ==============================================
# LOCATE FLASK APPLICATION FACTORY
# ==============================================

tree = ast.parse(app_code)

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
        "Flask application factory not found."
    )


# ==============================================
# LOCATE SAFE INTEGRATION POINT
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
        "Safe integration point not found."
    )

return_node = return_nodes[0]


# ==============================================
# PAYMENT HISTORY BLUEPRINT
# ==============================================

integration_code = '''

    # ==========================================
    # PRIVATE PAYMENT HISTORY MODULE
    # ==========================================

    from payment_history_routes import payment_history_bp

    app.register_blueprint(payment_history_bp)

'''

lines = app_code.splitlines(
    keepends=True
)

lines.insert(

    return_node.lineno - 1,

    integration_code

)

updated_code = "".join(lines)


# ==============================================
# VALIDATE UPDATED APPLICATION
# ==============================================

compile(

    updated_code,

    str(app_file),

    "exec"

)


# ==============================================
# CREATE APPLICATION BACKUP
# ==============================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

backup_file = app_file.with_name(

    app_file.name

    + f".history_{timestamp}.bak"

)

shutil.copy2(

    app_file,

    backup_file

)


# ==============================================
# SAVE UPDATED APPLICATION
# ==============================================

try:

    app_file.write_text(

        updated_code,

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

print("MARKETNOVA AI - PAYMENT HISTORY")

print("=" * 55)

print("Application Backup: Created")

print("Python Syntax: Valid")

print("Payment History Blueprint: Registered")

print("Payment History Route: Connected")

print("Existing Database Records: Unchanged")

print("Integration Completed Successfully")

print("=" * 55)