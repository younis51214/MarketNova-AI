# MARKETNOVA AI - PREDICTIVE INTEGRATION

import ast
import shutil
import subprocess
import inspect

from pathlib import Path
from datetime import datetime
from jinja2 import Environment

from services.dataset_service import (
    get_owned_dataset,
    get_dataset_path
)

from services.data_processing import load_dataset


path = Path("app.py")

source = path.read_text(encoding="utf-8-sig")

marker = "MARKETNOVA_PREDICTIVE_INTELLIGENCE_V1"

if marker in source:

    raise SystemExit(
        "Predictive Intelligence already integrated."
    )


print("Dataset service signatures:")

for function in [

    get_owned_dataset,

    get_dataset_path,

    load_dataset

]:

    print(function.__name__, inspect.signature(function))


# Check required argument counts.

inspect.signature(get_owned_dataset).bind(1, "sample-id")

inspect.signature(get_dataset_path).bind(1, 'sample-id')

inspect.signature(load_dataset).bind(Path("sample.csv"))


required = [

    "prediction_routes.py",

    "templates/modules/predictive_intelligence.html",

    "static/css/modules/predictive_intelligence.css",

    "static/css/modules/marketing_analytics.css",

    "static/js/modules/predictive_intelligence.js",

    "static/js/vendor/plotly.min.js"

]

for filename in required:

    asset = Path(filename)

    if not asset.is_file() or asset.stat().st_size == 0:

        raise RuntimeError(
            f"Missing asset: {filename}"
        )

    print("[PASS]", filename)


Environment().parse(

    Path(required[1]).read_text(encoding="utf-8-sig")

)

compile(

    Path(required[0]).read_text(encoding="utf-8-sig"),

    required[0],

    "exec"

)


node = shutil.which("node")

if node:

    subprocess.run(

        [node, "--check", required[4]],

        check=True

    )


tree = ast.parse(source)

factories = [

    item for item in tree.body

    if isinstance(item, ast.FunctionDef)

    and item.name == "create_app"

]

if len(factories) != 1:

    raise RuntimeError("Application factory not recognized.")


returns = [

    item for item in factories[0].body

    if isinstance(item, ast.Return)

    and isinstance(item.value, ast.Name)

    and item.value.id == "app"

]

if len(returns) != 1:

    raise RuntimeError("Application return not recognized.")


integration = '''

    # MARKETNOVA_PREDICTIVE_INTELLIGENCE_V1

    from prediction_routes import prediction_bp

    app.register_blueprint(prediction_bp)

'''


lines = source.splitlines(keepends=True)

lines.insert(returns[0].lineno - 1, integration)

updated = "".join(lines)

compile(updated, "app.py", "exec")


backup = Path("instance/backups") / (

    "predictive_intelligence_" +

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

    assert "/predictive-intelligence" in routes

    assert "/api/intelligence/forecast" in routes

    assert "/api/datasets" in routes

    assert "csrf" in app.extensions

    assert app.config.get("WTF_CSRF_ENABLED", True)

    app.jinja_env.get_template(

        "modules/predictive_intelligence.html"

    )

    with app.test_client() as client:

        response = client.get(

            "/predictive-intelligence"

        )

        assert response.status_code in (

            302, 303, 401, 403

        )

        print("[PASS] Guest dashboard access blocked.")

        response = client.post(

            "/api/intelligence/forecast",

            json={

                "dataset_id": "sample",

                "horizon": 30

            }

        )

        assert response.status_code == 400

        print("[PASS] Missing CSRF token rejected.")

    print("[PASS] Predictive dashboard registered.")

    print("[PASS] Forecast API registered.")

    print("[PASS] Existing dataset API available.")

except Exception:

    shutil.copy2(backup / "app.py", path)

    print("[ROLLBACK] Original app.py restored.")

    raise


print("=" * 60)

print("PREDICTIVE INTELLIGENCE INTEGRATION COMPLETED")

print("=" * 60)