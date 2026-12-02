
from pathlib import Path
from datetime import datetime

import ast
import shutil


# ==========================================
# MARKETNOVA AI - DATASET INTEGRATION
# ==========================================

path = Path("app.py")

if not path.is_file():

    raise SystemExit("app.py not found.")


source = path.read_text(
    encoding="utf-8"
)

tree = ast.parse(source)


# ==========================================
# FIND APPLICATION FACTORY
# ==========================================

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

    raise SystemExit(

        "create_app function not found."

    )


# ==========================================
# CHECK EXISTING INTEGRATION
# ==========================================

if "app.register_blueprint(dataset_bp)" in source:

    print("Dataset API is already integrated.")

    raise SystemExit(0)


# ==========================================
# LOCATE APPLICATION RETURN
# ==========================================

returns = [

    node

    for node in factory.body

    if isinstance(node, ast.Return)

    and isinstance(node.value, ast.Name)

    and node.value.id == "app"

]

if len(returns) != 1:

    raise SystemExit(

        "Unable to locate application return safely."

    )


# ==========================================
# PREPARE BACKUP
# ==========================================

timestamp = datetime.now().strftime(

    "%Y%m%d_%H%M%S_%f"

)

backup = Path(

    f"app.py.dataset_{timestamp}.bak"

)


# ==========================================
# INSERT BLUEPRINT REGISTRATION
# ==========================================

lines = source.splitlines(keepends=True)

position = returns[0].lineno - 1

indent = " " * returns[0].col_offset

integration = (

    "\n"

    + indent

    + "# MarketNova Dataset Analyzer\n"

    + indent

    + "from dataset_routes import dataset_bp\n"

    + indent

    + "app.register_blueprint(dataset_bp)\n\n"

)

lines.insert(

    position,

    integration

)

updated = "".join(lines)


# ==========================================
# VALIDATE BEFORE SAVING
# ==========================================

compile(

    updated,

    "app.py",

    "exec"

)

shutil.copy2(

    path,

    backup

)

path.write_text(

    updated,

    encoding="utf-8"

)

print("Backup created:", backup)

print("Dataset Blueprint: Connected")

print("Dataset Analyzer Route: Registered")

print("Dataset API Routes: Registered")

print("Python Syntax: Valid")

print("Integration completed successfully.")
