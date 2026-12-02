import ast
import shutil
import subprocess

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


app_path = Path("app.py")

hub_path = Path("intelligence_hub_routes.py")

source = app_path.read_text(encoding="utf-8-sig")

hub = hub_path.read_text(encoding="utf-8-sig")

marker = "MARKETNOVA_STRATEGY_TOOLS_V1"


if marker in source:

    raise SystemExit(
        "Strategy tools already integrated."
    )


required = [
    "strategy_routes.py",
    "services/intelligence/content_studio_engine.py",
    "services/intelligence/marketing_risk_engine.py",
    "services/intelligence/opportunity_engine.py",
    "services/intelligence/metric_validation.py",
    "templates/modules/strategy_intelligence.html",
    "static/js/modules/strategy_intelligence.js",
    "static/js/vendor/plotly.min.js",
    "static/css/modules/marketing_analytics.css",
    "static/css/modules/business_intelligence.css"
]


for filename in required:

    path = Path(filename)

    if not path.is_file() or path.stat().st_size == 0:

        raise RuntimeError(
            f"Missing required file: {filename}"
        )

    if path.suffix == ".py":

        compile(
            path.read_text(encoding="utf-8-sig"),
            filename,
            "exec"
        )

    print("[PASS]", filename)


Environment().parse(
    Path(required[5]).read_text(encoding="utf-8-sig")
)


node = shutil.which("node")

if node:

    subprocess.run(
        [node, "--check", required[6]],
        check=True
    )

else:

    print("[WARNING] Node.js unavailable.")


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
        "Application return not recognized."
    )


integration = '''

    # MARKETNOVA_STRATEGY_TOOLS_V1

    from strategy_routes import strategy_bp

    app.register_blueprint(strategy_bp)

'''


lines = source.splitlines(keepends=True)

lines.insert(
    returns[0].lineno - 1,
    integration
)

updated_app = "".join(lines)


target_routes = {
    "content": "/content-studio",
    "risk": "/marketing-risk",
    "opportunities": "/business-opportunities"
}


hub_tree = ast.parse(hub)

catalogs = [
    item.value
    for item in hub_tree.body
    if isinstance(item, ast.Assign)
    and any(
        isinstance(target, ast.Name)
        and target.id == "TOOLS"
        for target in item.targets
    )
]


if len(catalogs) != 1:

    raise RuntimeError(
        "Intelligence Hub catalog not recognized."
    )


hub_lines = hub.splitlines(keepends=True)

updated_features = set()


for item in catalogs[0].elts:

    if not isinstance(item, ast.Tuple):
        continue

    if len(item.elts) != 7:
        continue

    feature = ast.literal_eval(item.elts[0])

    if feature not in target_routes:
        continue

    route_node = item.elts[5]

    if ast.literal_eval(route_node) is not None:

        raise RuntimeError(
            f"Existing route detected: {feature}"
        )

    index = route_node.lineno - 1

    line = hub_lines[index]

    if line.strip() != "None,":

        raise RuntimeError(
            "Unexpected catalog formatting."
        )

    indentation = line[:len(line) - len(line.lstrip())]

    hub_lines[index] = (
        indentation
        + repr(target_routes[feature])
        + ",\n"
    )

    updated_features.add(feature)


if updated_features != set(target_routes):

    raise RuntimeError(
        "Required catalog entries not found."
    )


updated_hub = "".join(hub_lines)

compile(updated_app, "app.py", "exec")

compile(
    updated_hub,
    "intelligence_hub_routes.py",
    "exec"
)


backup = Path("instance/backups") / (
    "strategy_tools_"
    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(app_path, backup / app_path.name)

shutil.copy2(hub_path, backup / hub_path.name)


try:

    app_path.write_text(
        updated_app,
        encoding="utf-8"
    )

    hub_path.write_text(
        updated_hub,
        encoding="utf-8"
    )

    from app import app

    from intelligence_hub_routes import TOOLS

    routes = {
        rule.rule
        for rule in app.url_map.iter_rules()
    }

    assert len(TOOLS) == 18

    assert "csrf" in app.extensions

    assert app.config.get("WTF_CSRF_ENABLED") is True

    assert "/api/strategy/<tool_name>" in routes

    app.jinja_env.get_template(
        "modules/strategy_intelligence.html"
    )

    with app.test_client() as client:

        for route in target_routes.values():

            assert route in routes

            response = client.get(route)

            assert response.status_code in (
                302, 303, 401, 403
            )

            print("[PASS] Guest protection:", route)

        response = client.post(
            "/api/strategy/content-studio",
            json={}
        )

        assert response.status_code == 400

        print("[PASS] CSRF protection.")

    print("[PASS] Content Studio registered.")

    print("[PASS] Risk Detector registered.")

    print("[PASS] Opportunity Finder registered.")

    print("[PASS] Intelligence Hub updated.")

except Exception:

    shutil.copy2(
        backup / app_path.name,
        app_path
    )

    shutil.copy2(
        backup / hub_path.name,
        hub_path
    )

    print("[ROLLBACK] Original files restored.")

    raise


print("=" * 60)

print("STRATEGY INTELLIGENCE INTEGRATION COMPLETED")

print("=" * 60)