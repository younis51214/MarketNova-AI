# ==============================================
# MARKETNOVA AI
# AUTOMATIC USAGE DASHBOARD INTEGRATION
# ==============================================

import ast
import shutil

from pathlib import Path
from datetime import datetime


APP_FILE = Path("app.py")

BACKUP_DIR = Path("instance/backups")

TEMPLATE_FILE = Path("templates/usage_limits.html")

ROUTE_FILE = Path("usage_routes.py")


def integrate_usage_dashboard():

    print("=" * 60)
    print("MARKETNOVA AI - USAGE DASHBOARD INTEGRATION")
    print("=" * 60)

    # VERIFY REQUIRED FILES

    for file in [
        APP_FILE,
        TEMPLATE_FILE,
        ROUTE_FILE
    ]:

        if not file.is_file():
            raise RuntimeError(
                f"Required file missing: {file}"
            )

        if file.stat().st_size == 0:
            raise RuntimeError(
                f"Required file is empty: {file}"
            )

    print("[PASS] Required files verified")

    # READ APPLICATION

    original = APP_FILE.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(original)

    # FIND APPLICATION FACTORY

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
            "create_app() not found."
        )

    # CHECK EXISTING REGISTRATION

    for node in ast.walk(factory):

        if isinstance(node, ast.Call):

            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "register_blueprint"
                and node.args
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id == "usage_bp"
            ):

                print(
                    "[PASS] Usage dashboard already integrated"
                )

                return

    # FIND RETURN APP

    return_nodes = [
        node for node in factory.body
        if isinstance(node, ast.Return)
        and isinstance(node.value, ast.Name)
        and node.value.id == "app"
    ]

    if len(return_nodes) != 1:

        raise RuntimeError(
            "Unable to locate application return statement."
        )

    # BLUEPRINT INTEGRATION CODE

    integration_code = """
    # ==========================================
    # USAGE MONITORING DASHBOARD
    # ==========================================

    from usage_routes import usage_bp

    app.register_blueprint(usage_bp)

"""

    lines = original.splitlines(
        keepends=True
    )

    lines.insert(
        return_nodes[0].lineno - 1,
        integration_code
    )

    updated = "".join(lines)

    # VERIFY PYTHON SYNTAX

    compile(
        updated,
        str(APP_FILE),
        "exec"
    )

    print("[PASS] Integration syntax verified")

    # CREATE APPLICATION BACKUP

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup_file = BACKUP_DIR / (
        f"app_before_usage_dashboard_{timestamp}.py"
    )

    shutil.copy2(
        APP_FILE,
        backup_file
    )

    print("[PASS] Application backup created")

    # SAVE UPDATED APPLICATION

    try:

        APP_FILE.write_text(
            updated,
            encoding="utf-8"
        )

        compile(
            APP_FILE.read_text(
                encoding="utf-8"
            ),
            str(APP_FILE),
            "exec"
        )

    except Exception:

        shutil.copy2(
            backup_file,
            APP_FILE
        )

        raise

    print("[PASS] Usage dashboard blueprint integrated")

    print("[PASS] Existing application source preserved")

    print("=" * 60)

    print("USAGE DASHBOARD INTEGRATION COMPLETED")

    print("=" * 60)

    print("Direct URL:")

    print("http://127.0.0.1:8501/usage-limits")


if __name__ == "__main__":

    integrate_usage_dashboard()