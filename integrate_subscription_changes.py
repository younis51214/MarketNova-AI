# ==============================================
# MARKETNOVA AI
# SUBSCRIPTION CHANGE API INTEGRATION
# ==============================================

import ast
import shutil

from pathlib import Path
from datetime import datetime


path = Path("app.py")

source = path.read_text(
    encoding="utf-8-sig"
)

marker = "MARKETNOVA_SUBSCRIPTION_CHANGES_V1"

if marker in source:

    raise SystemExit(
        "Subscription change API already integrated."
    )


# ==============================================
# VALIDATE NEW API SOURCE
# ==============================================

routes_path = Path(
    "subscription_change_routes.py"
)

compile(

    routes_path.read_text(
        encoding="utf-8-sig"
    ),

    str(routes_path),

    "exec"

)

print("[PASS] Subscription API syntax validated.")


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
# REGISTER BLUEPRINT
# ==============================================

lines = source.splitlines(
    keepends=True
)

position = returns[0].lineno - 1

integration = """
    # MARKETNOVA_SUBSCRIPTION_CHANGES_V1
    from subscription_change_routes import subscription_change_bp

    app.register_blueprint(subscription_change_bp)

"""

lines.insert(
    position,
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

    "subscription_changes_"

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
# SAVE AND VERIFY INTEGRATION
# ==============================================

try:

    path.write_text(
        updated_source,
        encoding="utf-8"
    )

    from app import app
    from extensions import db
    from sqlalchemy import inspect

    if not app.config.get(
        "WTF_CSRF_ENABLED", True
    ):

        raise RuntimeError(
            "CSRF protection is disabled."
        )

    if "csrf" not in app.extensions:

        raise RuntimeError(
            "CSRF extension unavailable."
        )

    required_routes = {

        (
            "/api/subscriptions/pending-change",
            "GET"
        ),

        (
            "/api/subscriptions/downgrade",
            "POST"
        ),

        (
            "/api/subscriptions/downgrade/cancel",
            "POST"
        ),

        (
            "/api/subscriptions/change-history",
            "GET"
        )

    }

    registered_routes = {

        (rule.rule, method)

        for rule in app.url_map.iter_rules()

        for method in rule.methods

    }

    if not required_routes.issubset(
        registered_routes
    ):

        raise RuntimeError(
            "Required API routes missing."
        )

    with app.app_context():

        if not inspect(db.engine).has_table(
            "subscription_changes"
        ):

            raise RuntimeError(
                "Subscription change table missing."
            )

    print("[PASS] Subscription database verified.")
    print("[PASS] CSRF configuration verified.")
    print("[PASS] All four API routes registered.")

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
    "SUBSCRIPTION CHANGE API INTEGRATED"
)

print("=" * 55)
