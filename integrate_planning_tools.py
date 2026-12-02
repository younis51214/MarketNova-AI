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

marker = "MARKETNOVA_PLANNING_TOOLS_V1"

if marker in source:
    raise SystemExit("Planning tools already integrated.")


required = [

    "planning_routes.py",

    "services/intelligence/budget_optimizer_engine.py",

    "services/intelligence/business_simulator_engine.py",

    "templates/modules/planning_intelligence.html",

    "static/js/modules/planning_intelligence.js",

    "static/js/vendor/plotly.min.js",

    "static/css/modules/marketing_analytics.css",

    "static/css/modules/business_intelligence.css"

]

for filename in required:

    path = Path(filename)

    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"Missing required file: {filename}")

    print("[PASS]", filename)


for filename in required[:3]:

    compile(
        Path(filename).read_text(encoding="utf-8-sig"),
        filename,
        "exec"
    )


Environment().parse(
    Path(required[3]).read_text(encoding="utf-8-sig")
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

    # MARKETNOVA_PLANNING_TOOLS_V1

    from planning_routes import planning_bp

    app.register_blueprint(planning_bp)

'''

lines = source.splitlines(keepends=True)

lines.insert(
    returns[0].lineno - 1,
    integration
)

updated_app = "".join(lines)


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
    raise RuntimeError("Tool catalog not recognized.")


target_routes = {
    "budget": "/budget-optimizer",
    "simulator": "/business-simulator"
}

changes = []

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
        raise RuntimeError("Existing tool route detected.")

    changes.append(
        (route_node, target_routes[feature])
    )


if len(changes) != 2:
    raise RuntimeError("Tool catalog entries not recognized.")


hub_lines = hub.splitlines(keepends=True)

for node, route in changes:

    index = node.lineno - 1

    line = hub_lines[index]

    if line.strip() != "None,":
        raise RuntimeError("Unexpected catalog formatting.")

    indentation = line[:len(line) - len(line.lstrip())]

    hub_lines[index] = indentation + repr(route) + ",\n"


updated_hub = "".join(hub_lines)

compile(updated_app, "app.py", "exec")

compile(
    updated_hub,
    "intelligence_hub_routes.py",
    "exec"
)


backup = Path("instance/backups") / (
    "planning_tools_" +
    datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(app_path, backup / app_path.name)
shutil.copy2(hub_path, backup / hub_path.name)


try:

    app_path.write_text(updated_app, encoding="utf-8")

    hub_path.write_text(updated_hub, encoding="utf-8")

    from app import app

    from intelligence_hub_routes import TOOLS

    routes = {
        rule.rule
        for rule in app.url_map.iter_rules()
    }

    assert "/budget-optimizer" in routes

    assert "/business-simulator" in routes

    assert "/api/planning/<tool_name>" in routes

    assert "/intelligence-tools" in routes

    assert len(TOOLS) == 18

    assert "csrf" in app.extensions

    assert app.config.get("WTF_CSRF_ENABLED") is True

    app.jinja_env.get_template(
        "modules/planning_intelligence.html"
    )

    with app.test_client() as client:

        for route in target_routes.values():

            response = client.get(route)

            assert response.status_code in (
                302, 303, 401, 403
            )

            print("[PASS] Guest protection:", route)

        response = client.post(
            "/api/planning/business-simulator",
            json={}
        )

        assert response.status_code == 400

        print("[PASS] CSRF protection.")

    print("[PASS] Budget Optimizer registered.")

    print("[PASS] Business Simulator registered.")

    print("[PASS] Intelligence Hub updated.")

except Exception:

    shutil.copy2(backup / app_path.name, app_path)

    shutil.copy2(backup / hub_path.name, hub_path)

    print("[ROLLBACK] Original files restored.")

    raise


print("=" * 60)

print("PLANNING INTELLIGENCE INTEGRATION COMPLETED")

print("=" * 60)