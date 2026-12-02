# MARKETNOVA AI - ANALYTICS DASHBOARD INTEGRATION

import ast
import shutil
import subprocess

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


path = Path("app.py")

source = path.read_text(encoding="utf-8-sig")

marker = "MARKETNOVA_ANALYTICS_DASHBOARD_V1"


if marker in source:

    raise SystemExit(
        "Marketing Analytics already integrated."
    )


required = [

    Path("marketing_analytics_routes.py"),

    Path("templates/modules/marketing_analytics.html"),

    Path("static/css/modules/marketing_analytics.css"),

    Path("static/js/modules/marketing_analytics.js"),

    Path("static/js/vendor/plotly.min.js"),

    Path("static/images/logo.svg")

]


for asset in required:

    if not asset.is_file() or asset.stat().st_size == 0:

        raise RuntimeError(
            f"Missing required file: {asset}"
        )

    print("[PASS]", asset.name)


Environment().parse(

    required[1].read_text(encoding="utf-8-sig")

)


node = shutil.which("node")

if node:

    subprocess.run(

        [node, "--check", str(required[3])],

        check=True

    )

    print("[PASS] JavaScript syntax verified.")


tree = ast.parse(source)


factories = [

    item for item in tree.body

    if isinstance(item, ast.FunctionDef)

    and item.name == "create_app"

]


if len(factories) != 1:

    raise RuntimeError(
        "Application factory not recognized."
    )


returns = [

    item for item in factories[0].body

    if isinstance(item, ast.Return)

    and isinstance(item.value, ast.Name)

    and item.value.id == "app"

]


if len(returns) != 1:

    raise RuntimeError(
        "Application return point not recognized."
    )


integration = '''

    # MARKETNOVA_ANALYTICS_DASHBOARD_V1

    from marketing_analytics_routes import marketing_analytics_bp

    app.register_blueprint(marketing_analytics_bp)

'''


lines = source.splitlines(keepends=True)

lines.insert(returns[0].lineno - 1, integration)

updated = "".join(lines)


compile(updated, "app.py", "exec")


backup = Path("instance/backups") / (

    "marketing_analytics_" +

    datetime.now().strftime("%Y%m%d_%H%M%S_%f")

)


backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(path, backup / "app.py")


try:

    path.write_text(updated, encoding="utf-8")

    from app import app

    routes = {

        rule.rule

        for rule in app.url_map.iter_rules()

    }

    assert "/marketing-analytics" in routes

    assert "/api/intelligence/analyze" in routes

    assert "csrf" in app.extensions

    assert app.config.get("WTF_CSRF_ENABLED", True)

    app.jinja_env.get_template(

        "modules/marketing_analytics.html"

    )

    with app.test_client() as client:

        response = client.get("/marketing-analytics")

        assert response.status_code in (

            302, 303, 401, 403

        )

        print("[PASS] Guest dashboard access blocked.")

        for url in [

            "/static/css/modules/marketing_analytics.css",

            "/static/js/modules/marketing_analytics.js",

            "/static/js/vendor/plotly.min.js",

            "/static/images/logo.svg"

        ]:

            assert client.get(url).status_code == 200

            print("[PASS] Static asset:", url)

    print("[PASS] Original application preserved.")

    print("[PASS] Intelligence API connected.")

    print("[PASS] Marketing Analytics route registered.")

except Exception:

    shutil.copy2(backup / "app.py", path)

    print("[ROLLBACK] Original application restored.")

    raise


print("=" * 55)

print("MARKETING ANALYTICS DASHBOARD INTEGRATED")

print("=" * 55)