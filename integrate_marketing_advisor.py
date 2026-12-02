import ast
import shutil
import subprocess

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


path = Path("app.py")

source = path.read_text(encoding="utf-8-sig")

marker = "MARKETNOVA_ADVISOR_V1"

if marker in source:

    raise SystemExit("Marketing Advisor already integrated.")


required = [

    "advisor_routes.py",

    "services/intelligence/advisor_engine.py",

    "templates/modules/marketing_advisor.html",

    "static/css/modules/marketing_advisor.css",

    "static/js/modules/marketing_advisor.js",

    "static/css/modules/marketing_analytics.css"

]

for filename in required:

    asset = Path(filename)

    if not asset.is_file() or asset.stat().st_size == 0:

        raise RuntimeError(f"Missing file: {filename}")

    print("[PASS]", filename)


Environment().parse(

    Path(required[2]).read_text(encoding="utf-8-sig")

)


for filename in required[:2]:

    compile(

        Path(filename).read_text(encoding="utf-8-sig"),

        filename,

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

    # MARKETNOVA_ADVISOR_V1

    from advisor_routes import advisor_bp

    app.register_blueprint(advisor_bp)

'''


lines = source.splitlines(keepends=True)

lines.insert(returns[0].lineno - 1, integration)

updated = "".join(lines)

compile(updated, "app.py", "exec")


backup = Path("instance/backups") / (

    "marketing_advisor_" +

    datetime.now().strftime("%Y%m%d_%H%M%S_%f")

)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(path, backup / "app.py")


try:

    path.write_text(updated, encoding="utf-8")

    from app import app

    routes = {

        rule.rule for rule in app.url_map.iter_rules()

    }

    assert "/marketing-advisor" in routes

    assert "/api/intelligence/advisor" in routes

    assert "csrf" in app.extensions

    assert app.config.get("WTF_CSRF_ENABLED", True)

    app.jinja_env.get_template(

        "modules/marketing_advisor.html"

    )

    with app.test_client() as client:

        response = client.get("/marketing-advisor")

        assert response.status_code in (302, 303, 401, 403)

        print("[PASS] Guest access blocked.")

        response = client.post(

            "/api/intelligence/advisor",

            json={"revenue": 1000}

        )

        assert response.status_code == 400

        print("[PASS] CSRF protection verified.")

    print("[PASS] Marketing Advisor dashboard registered.")

    print("[PASS] Marketing Advisor API registered.")

except Exception:

    shutil.copy2(backup / "app.py", path)

    print("[ROLLBACK] Original app.py restored.")

    raise


print("=" * 55)

print("MARKETING ADVISOR INTEGRATION COMPLETED")

print("=" * 55)