# MARKETNOVA AI - INTELLIGENCE HUB INTEGRATION

import ast
import re
import shutil

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


app_path = Path("app.py")

dashboard_path = Path("templates/dashboard.html")

source = app_path.read_text(encoding="utf-8-sig")

dashboard = dashboard_path.read_text(
    encoding="utf-8-sig"
)

marker = "MARKETNOVA_INTELLIGENCE_HUB_V1"

nav_marker = "MARKETNOVA_HUB_NAVIGATION_V1"


if marker in source or nav_marker in dashboard:

    raise SystemExit(
        "Existing integration detected. Check current routes."
    )


required = [

    "intelligence_hub_routes.py",

    "templates/modules/intelligence_hub.html",

    "static/css/modules/intelligence_hub.css",

    "static/css/modules/marketing_analytics.css",

    "static/images/logo.svg"

]


for filename in required:

    path = Path(filename)

    if not path.is_file() or path.stat().st_size == 0:

        raise RuntimeError(
            f"Missing required file: {filename}"
        )

    print("[PASS]", filename)


tree = ast.parse(source)

factories = [

    node for node in tree.body

    if isinstance(node, ast.FunctionDef)

    and node.name == "create_app"

]


if len(factories) != 1:

    raise RuntimeError(
        "Application factory not recognized."
    )


returns = [

    node for node in factories[0].body

    if isinstance(node, ast.Return)

    and isinstance(node.value, ast.Name)

    and node.value.id == "app"

]


if len(returns) != 1:

    raise RuntimeError(
        "Application return point not recognized."
    )


integration = '''

    # MARKETNOVA_INTELLIGENCE_HUB_V1

    from intelligence_hub_routes import hub_bp

    app.register_blueprint(hub_bp)

'''


lines = source.splitlines(keepends=True)

lines.insert(
    returns[0].lineno - 1,
    integration
)

updated_app = "".join(lines)


navigation = '''

<!-- MARKETNOVA_HUB_NAVIGATION_V1 -->

<section style="
    margin:20px;
    padding:24px;
    border:1px solid #334155;
    border-radius:16px;
    background:linear-gradient(120deg,#101d35,#20143d);
    color:#f1f5f9;
">

    <small style="
        color:#67e8f9;
        letter-spacing:2px;
    ">
        MARKETNOVA INTELLIGENCE
    </small>

    <h2 style="margin:12px 0;">
        Intelligence Tools Workspace
    </h2>

    <p style="
        color:#94a3b8;
        margin-bottom:20px;
    ">
        Explore marketing analytics, predictive intelligence,
        strategic recommendations and business tools.
    </p>

    <a href="/intelligence-tools"
       style="
           display:inline-block;
           padding:12px 20px;
           background:linear-gradient(120deg,#0369a1,#6d28d9);
           border-radius:9px;
           color:white;
           text-decoration:none;
           font-weight:600;
       ">

        Explore Intelligence Tools &rarr;

    </a>

</section>

<!-- MARKETNOVA_HUB_NAVIGATION_END -->

'''


matches = list(

    re.finditer(
        r"<main\b[^>]*>",
        dashboard,
        flags=re.IGNORECASE
    )

)


if len(matches) != 1:

    raise RuntimeError(
        "Dashboard insertion point not recognized. "
        "No existing files changed."
    )


position = matches[0].end()

updated_dashboard = (

    dashboard[:position]

    + navigation

    + dashboard[position:]

)


compile(updated_app, "app.py", "exec")

Environment().parse(updated_dashboard)

Environment().parse(

    Path(
        "templates/modules/intelligence_hub.html"
    ).read_text(encoding="utf-8-sig")

)


backup = Path("instance/backups") / (

    "intelligence_hub_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")

)


backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(
    app_path,
    backup / "app.py"
)

shutil.copy2(
    dashboard_path,
    backup / "dashboard.html"
)


try:

    app_path.write_text(
        updated_app,
        encoding="utf-8"
    )

    dashboard_path.write_text(
        updated_dashboard,
        encoding="utf-8"
    )

    from app import app

    from intelligence_hub_routes import TOOLS

    routes = {

        rule.rule

        for rule in app.url_map.iter_rules()

    }

    assert "/intelligence-tools" in routes

    assert "/dashboard" in routes

    assert len(TOOLS) == 18

    assert len({tool[0] for tool in TOOLS}) == 18

    assert "csrf" in app.extensions

    app.jinja_env.get_template(
        "modules/intelligence_hub.html"
    )

    app.jinja_env.get_template(
        "dashboard.html"
    )

    with app.test_client() as client:

        response = client.get(
            "/intelligence-tools"
        )

        assert response.status_code in (
            302, 303, 401, 403
        )

        print("[PASS] Guest access blocked.")

        response = client.get(
            "/static/css/modules/intelligence_hub.css"
        )

        assert response.status_code == 200

        print("[PASS] Intelligence Hub stylesheet.")

    print("[PASS] All 18 tools registered in catalog.")

    print("[PASS] Dashboard navigation integrated.")

    print("[PASS] Original dashboard content preserved.")

    print("[PASS] Intelligence Hub route registered.")

except Exception:

    shutil.copy2(
        backup / "app.py",
        app_path
    )

    shutil.copy2(
        backup / "dashboard.html",
        dashboard_path
    )

    print("[ROLLBACK] Original files restored.")

    raise


print("=" * 60)

print("INTELLIGENCE TOOLS HUB INTEGRATION COMPLETED")

print("=" * 60)