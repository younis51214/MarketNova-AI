# ==============================================
# MARKETNOVA AI
# AUTOMATIC ROUTE SECURITY INTEGRATION
# ==============================================

import ast
import shutil

from pathlib import Path
from datetime import datetime


APP_FILE = Path("app.py")

BACKUP_DIR = Path("instance/backups")


def integrate_route_protection():

    print("=" * 60)

    print("MARKETNOVA AI - ROUTE SECURITY")

    print("=" * 60)

    original = APP_FILE.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(original)

    factory = next(
        (
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "create_app"
        ),
        None
    )

    if factory is None:

        raise RuntimeError(
            "Application factory not found."
        )

    # PREVENT DUPLICATE INTEGRATION

    for node in factory.body:

        if isinstance(node, ast.Expr):

            call = node.value

            if (
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Name)
                and call.func.id == "register_route_protection"
            ):

                print(
                    "[PASS] Route protection already integrated"
                )

                return

    # FIND APPLICATION RETURN STATEMENT

    return_nodes = [
        node for node in factory.body
        if isinstance(node, ast.Return)
        and isinstance(node.value, ast.Name)
        and node.value.id == "app"
    ]

    if len(return_nodes) != 1:

        raise RuntimeError(
            "Unable to locate return app."
        )

    integration_code = """
    # ==========================================
    # CENTRAL BACKEND ROUTE PROTECTION
    # ==========================================

    from route_protection import register_route_protection

    register_route_protection(app)

"""

    lines = original.splitlines(
        keepends=True
    )

    lines.insert(
        return_nodes[0].lineno - 1,
        integration_code
    )

    updated = "".join(lines)

    # VALIDATE PYTHON SYNTAX

    compile(
        updated,
        str(APP_FILE),
        "exec"
    )

    print("[PASS] Integration syntax verified")

    # CREATE AUTOMATIC BACKUP

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = BACKUP_DIR / (
        f"app_before_route_protection_{timestamp}.py"
    )

    shutil.copy2(
        APP_FILE,
        backup
    )

    print("[PASS] Application backup created")

    # SAVE AND VERIFY APPLICATION

    try:

        APP_FILE.write_text(
            updated,
            encoding="utf-8"
        )

        compile(
            APP_FILE.read_text(encoding="utf-8"),
            str(APP_FILE),
            "exec"
        )

        from app import app

        if not app.extensions.get(
            "marketnova_route_protection"
        ):

            raise RuntimeError(
                "Route protection registration failed."
            )

        from route_protection import FEATURE_ROUTE_MAPPING

        for endpoint in FEATURE_ROUTE_MAPPING:

            if endpoint not in app.view_functions:

                raise RuntimeError(
                    f"Endpoint missing: {endpoint}"
                )

            print(f"[PASS] Protected: {endpoint}")

    except Exception:

        shutil.copy2(
            backup,
            APP_FILE
        )

        print("[ROLLBACK] Original application restored")

        raise

    print("=" * 60)

    print("ROUTE PROTECTION INTEGRATION COMPLETED")

    print("=" * 60)


if __name__ == "__main__":

    integrate_route_protection()