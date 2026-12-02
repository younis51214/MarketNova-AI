# ==============================================
# MARKETNOVA AI
# AUTOMATIC SUBSCRIPTION CHANGE INTEGRATION
# Intelligence Beyond Data
# ==============================================

import ast
import shutil

from pathlib import Path
from datetime import datetime


path = Path("app.py")

source = path.read_text(
    encoding="utf-8-sig"
)

marker = "MARKETNOVA_SUBSCRIPTION_EXECUTOR_V1"

if marker in source:

    raise SystemExit(
        "Subscription executor already integrated."
    )


# ==============================================
# VERIFY EXECUTION ENGINE
# ==============================================

executor_path = Path(
    "services/subscription_change_executor.py"
)

compile(

    executor_path.read_text(
        encoding="utf-8-sig"
    ),

    str(executor_path),

    "exec"

)

print("[PASS] Execution engine syntax validated.")


# ==============================================
# LOCATE APPLICATION FACTORY
# ==============================================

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

factory = factories[0]

returns = [

    node for node in factory.body

    if isinstance(node, ast.Return)

    and isinstance(node.value, ast.Name)

    and node.value.id == "app"

]

if len(returns) != 1:

    raise RuntimeError(
        "Application return point not recognized."
    )


# ==============================================
# AUTOMATIC EXECUTION REGISTRATION
# ==============================================

integration = """
    # MARKETNOVA_SUBSCRIPTION_EXECUTOR_V1

    from services.subscription_change_executor import (
        process_due_subscription_changes
    )

    @app.before_request
    def execute_scheduled_subscription_changes():

        from flask import request
        from flask_login import current_user

        monitored_routes = {
            "/my-subscription",
            "/api/subscriptions/pending-change",
            "/api/subscriptions/change-history"
        }

        if request.method != "GET":

            return None

        if request.path not in monitored_routes:

            return None

        if not current_user.is_authenticated:

            return None

        process_due_subscription_changes()

        return None

"""

lines = source.splitlines(
    keepends=True
)

lines.insert(

    returns[0].lineno - 1,

    integration

)

updated_source = "".join(lines)

compile(

    updated_source,

    str(path),

    "exec"

)

print("[PASS] Application syntax validated.")


# ==============================================
# CREATE APPLICATION BACKUP
# ==============================================

backup = Path("instance/backups") / (

    "subscription_executor_"

    + datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

)

backup.mkdir(
    parents=True,
    exist_ok=True
)

shutil.copy2(

    path,

    backup / "app.py"

)

print("[PASS] Application backup created.")


# ==============================================
# SAVE AND VERIFY
# ==============================================

try:

    path.write_text(

        updated_source,

        encoding="utf-8"

    )

    from app import app
    from extensions import db
    from sqlalchemy import inspect

    registered_hooks = [

        function.__name__

        for functions in app.before_request_funcs.values()

        for function in functions

    ]

    if (
        "execute_scheduled_subscription_changes"
        not in registered_hooks
    ):

        raise RuntimeError(
            "Subscription execution hook missing."
        )

    with app.app_context():

        inspector = inspect(db.engine)

        if not inspector.has_table(
            "subscription_changes"
        ):

            raise RuntimeError(
                "Subscription change table missing."
            )

    print("[PASS] Subscription database verified.")

    print("[PASS] Automatic execution hook registered.")

    print("[PASS] Execution limited to subscription pages.")

except Exception:

    shutil.copy2(

        backup / "app.py",

        path

    )

    print(
        "[ROLLBACK] Original application restored."
    )

    raise


print("=" * 55)

print(
    "AUTOMATIC SUBSCRIPTION EXECUTION INTEGRATED"
)

print("=" * 55)