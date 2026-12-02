import ast
import re
import shutil
import subprocess

from pathlib import Path
from datetime import datetime

from jinja2 import Environment


app_path = Path("app.py")

marker = "MARKETNOVA_DATASET_CONNECTOR_V1"

templates = [

    Path("templates/modules/marketing_analytics.html"),

    Path("templates/modules/marketing_advisor.html"),

    Path("templates/modules/business_intelligence.html"),

    Path("templates/modules/final_intelligence.html")
]


required = [

    Path("dataset_connector_routes.py"),

    Path("services/intelligence/dataset_connector.py"),

    Path("services/intelligence/dataset_compatibility.py"),

    Path("static/js/modules/dataset_connector.js"),

    Path("static/css/modules/dataset_connector.css"),

    app_path,

    *templates
]


for path in required:

    if not path.is_file() or not path.stat().st_size:

        raise RuntimeError(
            f"Required file missing: {path}"
        )

    if path.suffix == ".py":

        compile(

            path.read_text(encoding="utf-8-sig"),

            str(path),

            "exec"
        )

    print("[PASS]", path)


node = shutil.which("node")

if node:

    subprocess.run(

        [
            node,
            "--check",
            "static/js/modules/dataset_connector.js"
        ],

        check=True
    )


source = app_path.read_text(
    encoding="utf-8-sig"
)


updated = {}


if marker not in source:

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

    integration = """

    # MARKETNOVA_DATASET_CONNECTOR_V1

    from dataset_connector_routes import dataset_connector_bp

    app.register_blueprint(dataset_connector_bp)

"""

    lines = source.splitlines(
        keepends=True
    )

    lines.insert(
        returns[0].lineno - 1,
        integration
    )

    updated[app_path] = "".join(lines)

else:

    updated[app_path] = source


compile(
    updated[app_path],
    str(app_path),
    "exec"
)


assets = """
<!-- MARKETNOVA_DATASET_CONNECTOR_ASSETS_V1 -->

<link rel="stylesheet"
      href="{{ url_for('static', filename='css/modules/dataset_connector.css') }}">

<script defer
        src="{{ url_for('static', filename='js/modules/dataset_connector.js') }}">
</script>

"""


for path in templates:

    html = path.read_text(
        encoding="utf-8-sig"
    )

    if "MARKETNOVA_DATASET_CONNECTOR_ASSETS_V1" not in html:

        matches = list(

            re.finditer(

                r"</head\s*>",

                html,

                re.IGNORECASE
            )
        )

        if len(matches) != 1:

            raise RuntimeError(
                f"Template head not recognized: {path}"
            )

        index = matches[0].start()

        html = (
            html[:index]
            + assets
            + html[index:]
        )

    Environment().parse(html)

    updated[path] = html


backup = Path("instance/backups") / (

    "dataset_connector_"

    + datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )
)

backup.mkdir(
    parents=True,
    exist_ok=True
)


for path in updated:

    destination = backup / path

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    shutil.copy2(
        path,
        destination
    )


try:

    for path, content in updated.items():

        path.write_text(
            content,
            encoding="utf-8"
        )

    from app import app

    routes = {
        rule.rule
        for rule in app.url_map.iter_rules()
    }

    assert "/api/dataset-connector/inspect" in routes

    assert "csrf" in app.extensions

    assert app.config.get(
        "WTF_CSRF_ENABLED"
    ) is True

    print("[PASS] Secure connector API registered.")

    with app.test_client() as client:

        response = client.post(

            "/api/dataset-connector/inspect",

            json={}
        )

        assert response.status_code == 400

        print("[PASS] Missing CSRF token rejected.")

        for asset in [

            "/static/js/modules/dataset_connector.js",

            "/static/css/modules/dataset_connector.css"
        ]:

            response = client.get(asset)

            assert response.status_code == 200

            print("[PASS] Static asset:", asset)

    for path in templates:

        name = path.relative_to(
            "templates"
        ).as_posix()

        app.jinja_env.get_template(name)

        print("[PASS] Template:", name)

    print("=" * 60)

    print("DATASET CONNECTOR INTEGRATION COMPLETED")

    print("=" * 60)

except Exception:

    for path in updated:

        shutil.copy2(
            backup / path,
            path
        )

    print("[ROLLBACK] Original files restored.")

    raise


print("Backup location:", backup)