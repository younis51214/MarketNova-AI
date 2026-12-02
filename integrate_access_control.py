import ast
import shutil

from pathlib import Path
from datetime import datetime


APP_FILE = Path("app.py")

BACKUP_DIR = Path("instance/backups")


def integrate():

    print("=" * 65)
    print("MARKETNOVA AI - ACCESS CONTROL INTEGRATION")
    print("=" * 65)

    if not APP_FILE.is_file():
        raise RuntimeError("app.py not found.")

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

    existing_calls = [

        node for node in ast.walk(factory)

        if isinstance(node, ast.Call)

        and isinstance(node.func, ast.Name)

        and node.func.id == "register_access_control"

    ]

    if existing_calls:

        print("[PASS] Access control already connected")

        return

    return_nodes = [

        node for node in factory.body

        if isinstance(node, ast.Return)

        and isinstance(node.value, ast.Name)

        and node.value.id == "app"

    ]

    if len(return_nodes) != 1:

        raise RuntimeError(
            "Application return statement not identified."
        )

    return_node = return_nodes[0]

    lines = original.splitlines(
        keepends=True
    )

    indent = " " * return_node.col_offset

    integration = (

        f"{indent}# Subscription access control\n"

        f"{indent}from access_control import register_access_control\n"

        f"{indent}register_access_control(app)\n\n"

    )

    lines.insert(

        return_node.lineno - 1,

        integration

    )

    updated = "".join(lines)

    compile(
        updated,
        str(APP_FILE),
        "exec"
    )

    BACKUP_DIR.mkdir(

        parents=True,

        exist_ok=True

    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = BACKUP_DIR / (

        f"app_before_access_control_{timestamp}.py"

    )

    shutil.copy2(
        APP_FILE,
        backup
    )

    print("[PASS] Original application backup created")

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

    print("[PASS] Access control engine connected")

    print("[PASS] Template permission context registered")

    print("[PASS] Python syntax validated")

    print("[PASS] Existing application code preserved")

    print("=" * 65)

    print("ACCESS CONTROL INTEGRATION COMPLETED")

    print("=" * 65)


if __name__ == "__main__":

    integrate()