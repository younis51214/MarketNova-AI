# MARKETNOVA AI - INTELLIGENCE API INTEGRATION

import ast
import shutil

from pathlib import Path
from datetime import datetime


path = Path("app.py")

source = path.read_text(encoding="utf-8-sig")

marker = "MARKETNOVA_INTELLIGENCE_API_V1"


if marker in source:

    raise SystemExit(
        "Intelligence API already integrated."
    )


tree = ast.parse(source)


factories = [

    node

    for node in tree.body

    if isinstance(node, ast.FunctionDef)

    and node.name == "create_app"

]


if len(factories) != 1:

    raise RuntimeError(
        "Application factory not recognized."
    )


factory = factories[0]


returns = [

    node

    for node in factory.body

    if isinstance(node, ast.Return)

    and isinstance(node.value, ast.Name)

    and node.value.id == "app"

]


if len(returns) != 1:

    raise RuntimeError(
        "Application return point not recognized."
    )


integration = '''

    # MARKETNOVA_INTELLIGENCE_API_V1

    from intelligence_routes import intelligence_bp

    app.register_blueprint(intelligence_bp)

'''


lines = source.splitlines(keepends=True)

position = returns[0].lineno - 1

lines.insert(position, integration)

updated = "".join(lines)


compile(updated, "app.py", "exec")

print("[PASS] Application syntax verified.")


backup = Path("instance/backups") / (

    "intelligence_api_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")

)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(path, backup / "app.py")

print("[PASS] Application backup created.")


try:

    path.write_text(
        updated,
        encoding="utf-8"
    )

    from app import app

    routes = {

        rule.rule

        for rule in app.url_map.iter_rules()

    }

    required = {

        "/api/intelligence/status",

        "/api/intelligence/analyze"

    }

    if not required.issubset(routes):

        raise RuntimeError(
            "Intelligence routes missing."
        )

    if not app.config.get("WTF_CSRF_ENABLED", True):

        raise RuntimeError(
            "CSRF protection disabled."
        )

    if "csrf" not in app.extensions:

        raise RuntimeError(
            "CSRF extension unavailable."
        )

    print("[PASS] CSRF protection verified.")

    print("[PASS] Intelligence status route.")

    print("[PASS] Marketing analysis route.")

except Exception:

    shutil.copy2(
        backup / "app.py",
        path
    )

    print("[ROLLBACK] Original app.py restored.")

    raise


print("=" * 55)

print("INTELLIGENCE API INTEGRATION COMPLETED")

print("=" * 55)