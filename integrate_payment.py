import ast
import shutil

from pathlib import Path
from datetime import datetime


# ==============================================
# APPLICATION FILES
# ==============================================

app_file = Path("app.py")
config_file = Path("config.py")

app_code = app_file.read_text(
    encoding="utf-8"
)

config_code = config_file.read_text(
    encoding="utf-8"
)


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
# REGISTER PAYMENT BLUEPRINT
# ==============================================

if "app.register_blueprint(payment_bp)" not in app_code:

    return_nodes = [

        node

        for node in factory.body

        if isinstance(node, ast.Return)

        and isinstance(node.value, ast.Name)

        and node.value.id == "app"

    ]

    if len(return_nodes) != 1:

        raise RuntimeError(
            "Safe application integration point not found."
        )

    return_node = return_nodes[0]

    lines = app_code.splitlines(
        keepends=True
    )

    integration_code = '''

    # ==========================================
    # SECURE PAYMENT SYSTEM
    # ==========================================

    from payment_models import PaymentTransaction

    from payment_routes import payment_bp

    app.register_blueprint(payment_bp)

'''

    lines.insert(

        return_node.lineno - 1,

        integration_code

    )

    app_code = "".join(lines)


# ==============================================
# CONFIGURE DEVELOPMENT TEST MODE
# ==============================================

config_tree = ast.parse(config_code)

config_class = next(

    (
        node

        for node in config_tree.body

        if isinstance(node, ast.ClassDef)

        and node.name == "Config"
    ),

    None

)

if config_class is None:

    raise RuntimeError(
        "Configuration class not found."
    )


if "PAYMENT_TEST_MODE" not in config_code:

    config_lines = config_code.splitlines(
        keepends=True
    )

    payment_config = '''

    # ==========================================
    # PAYMENT SECURITY CONFIGURATION
    # ==========================================

    PAYMENT_TEST_MODE = (

        APP_ENV == "development"

        and __import__("os").getenv(
            "PAYMENT_TEST_MODE",
            "false"
        ).strip().lower() == "true"

    )

'''

    config_lines.insert(

        config_class.end_lineno,

        payment_config

    )

    config_code = "".join(config_lines)


# ==============================================
# VALIDATE PYTHON SYNTAX
# ==============================================

compile(
    app_code,
    str(app_file),
    "exec"
)

compile(
    config_code,
    str(config_file),
    "exec"
)


# ==============================================
# CREATE AUTOMATIC BACKUPS
# ==============================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

updates = {

    app_file: app_code,

    config_file: config_code

}

backups = {}

for file in updates:

    backup = file.with_name(

        file.name

        + f".payment_{timestamp}.bak"

    )

    shutil.copy2(
        file,
        backup
    )

    backups[file] = backup


# ==============================================
# SAVE APPLICATION INTEGRATION
# ==============================================

try:

    for file, content in updates.items():

        file.write_text(

            content,

            encoding="utf-8"

        )

except Exception:

    for file, backup in backups.items():

        shutil.copy2(
            backup,
            file
        )

    raise


# ==============================================
# INTEGRATION REPORT
# ==============================================

print("=" * 55)

print("MARKETNOVA AI - PAYMENT INTEGRATION")

print("=" * 55)

print("Application Backup: Created")

print("Configuration Backup: Created")

print("Python Syntax: Valid")

print("Payment Blueprint: Registered")

print("Payment Model: Imported")

print("Development Test Mode: Configured")

print("Integration Files Updated Successfully")

print("=" * 55)