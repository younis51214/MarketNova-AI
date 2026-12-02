import ast
import shutil

from pathlib import Path
from datetime import datetime


APP_FILE = Path("app.py")
BACKUP_DIR = Path("instance/backups")


ROUTE_CODE = '''
    @app.get("/access-denied")
    def access_denied_preview():

        from flask import abort
        from access_control import (
            is_verified_account,
            can_access_feature,
            access_denied_response
        )
        from payment_service import is_test_mode_enabled

        if not is_test_mode_enabled():
            abort(404)

        if not is_verified_account():
            abort(403)

        if can_access_feature("automation"):
            return "Your plan already includes this feature."

        return access_denied_response("automation")

'''


def fix_application():

    print("=" * 60)
    print("MARKETNOVA AI - APPLICATION REPAIR")
    print("=" * 60)

    if not APP_FILE.is_file():
        raise RuntimeError("app.py not found.")

    original = APP_FILE.read_text(
        encoding="utf-8"
    )

    # Fix decorator indentation

    updated = original.replace(
        '        @app.get("/access-denied")',
        '    @app.get("/access-denied")'
    )

    tree = ast.parse(updated)

    factory = next(
        (
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "create_app"
        ),
        None
    )

    if factory is None:
        raise RuntimeError("create_app not found.")

    # Check existing route

    existing_route = any(
        isinstance(node, ast.FunctionDef)
        and node.name == "access_denied_preview"
        for node in factory.body
    )

    if not existing_route:

        return_nodes = [
            node for node in factory.body
            if isinstance(node, ast.Return)
            and isinstance(node.value, ast.Name)
            and node.value.id == "app"
        ]

        if len(return_nodes) != 1:
            raise RuntimeError("return app not found.")

        lines = updated.splitlines(
            keepends=True
        )

        lines.insert(
            return_nodes[0].lineno - 1,
            ROUTE_CODE
        )

        updated = "".join(lines)

    # Validate corrected application

    compile(
        updated,
        str(APP_FILE),
        "exec"
    )

    # Create backup

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = BACKUP_DIR / (
        f"app_before_repair_{timestamp}.py"
    )

    shutil.copy2(
        APP_FILE,
        backup
    )

    print("[PASS] Original application backup created")

    # Save corrected application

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

    except Exception:

        shutil.copy2(
            backup,
            APP_FILE
        )

        raise

    print("[PASS] Application syntax verified")
    print("[PASS] Decorator indentation corrected")
    print("[PASS] Access denied route added or preserved")
    print("[PASS] Existing source code preserved")

    print("=" * 60)
    print("APPLICATION REPAIR COMPLETED")
    print("=" * 60)

    print("Direct URL:")
    print("http://127.0.0.1:8501/access-denied")


if __name__ == "__main__":

    fix_application()