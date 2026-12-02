
from pathlib import Path
from datetime import datetime
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parent

APP = ROOT / "app.py"
STRATEGY = ROOT / "strategy_routes.py"

MARKER = "MARKETNOVA_PRODUCT_STUDIO_V1"

REQUIRED_FILES = [
    "services/product_design_engine.py",
    "product_studio_routes.py",
    "templates/modules/product_studio.html",
    "static/css/studio/product_studio.css",
    "static/js/studio/product_studio.js",
    "static/vendor/three/node_modules/three/build/three.module.js",
    "static/vendor/three/node_modules/three/build/three.core.js",
    "static/vendor/three/node_modules/three/examples/jsm/controls/OrbitControls.js",
    "static/vendor/three/node_modules/three/examples/jsm/exporters/GLTFExporter.js",
    "static/vendor/three/node_modules/three/examples/jsm/environments/RoomEnvironment.js"
]


def verify_files():

    for filename in REQUIRED_FILES:

        path = ROOT / filename

        if not path.is_file() or path.stat().st_size == 0:

            raise RuntimeError(
                f"Required file missing or empty: {filename}"
            )

        print(f"[PASS] {filename}")


def main():

    verify_files()

    subprocess.run(
        [
            "node",
            "--input-type=module",
            "--check"
        ],
        input=(
            ROOT / "static/js/studio/product_studio.js"
        ).read_text(encoding="utf-8"),
        text=True,
        check=True
    )

    print("[PASS] JavaScript syntax")

    original_app = APP.read_bytes()
    original_strategy = STRATEGY.read_bytes()

    app_code = APP.read_text(encoding="utf-8")
    strategy_code = STRATEGY.read_text(encoding="utf-8")

    app_anchor = "    app.register_blueprint(strategy_bp)"

    strategy_anchor = '    return render_tool("content-studio")'

    app_addition = (
        "\n\n"
        f"    # {MARKER}\n"
        "    from product_studio_routes import product_studio_bp\n"
        "    app.register_blueprint(product_studio_bp)\n"
    )

    strategy_replacement = (
        f"    # {MARKER}\n"
        "    from product_studio_routes import render_product_studio\n"
        "    return render_product_studio()"
    )

    if MARKER in app_code or MARKER in strategy_code:

        if not (
            app_anchor + app_addition in app_code
            and strategy_replacement in strategy_code
        ):

            raise RuntimeError(
                "Partial or modified integration detected."
            )

        print("Product Studio integration already present.")

        updated_app = app_code
        updated_strategy = strategy_code

    else:

        if app_code.count(app_anchor) != 1:

            raise RuntimeError(
                "Application integration point not recognized."
            )

        if strategy_code.count(strategy_anchor) != 1:

            raise RuntimeError(
                "Content Studio route not recognized."
            )

        updated_app = app_code.replace(
            app_anchor,
            app_anchor + app_addition,
            1
        )

        updated_strategy = strategy_code.replace(
            strategy_anchor,
            strategy_replacement,
            1
        )

    compile(updated_app, str(APP), "exec")

    compile(
        updated_strategy,
        str(STRATEGY),
        "exec"
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = (
        ROOT / "instance" / "backups"
        / f"product_studio_{timestamp}"
    )

    backup.mkdir(parents=True, exist_ok=False)

    shutil.copy2(APP, backup / "app.py")

    shutil.copy2(
        STRATEGY,
        backup / "strategy_routes.py"
    )

    print(f"[PASS] Backup created: {backup}")

    try:

        APP.write_text(
            updated_app,
            encoding="utf-8"
        )

        STRATEGY.write_text(
            updated_strategy,
            encoding="utf-8"
        )

        test_code = """
from app import app

rules = list(app.url_map.iter_rules())

required = [
    "/content-studio",
    "/api/product-studio/config",
    "/api/product-studio/generate",
    "/marketing-risk",
    "/business-opportunities"
]

for route in required:
    matches = [r for r in rules if r.rule == route]
    assert len(matches) == 1, route
    print("[PASS] Route:", route)

with app.app_context():
    app.jinja_env.get_template(
        "modules/product_studio.html"
    )

print("[PASS] Product Studio template")

assert app.config.get("WTF_CSRF_ENABLED", True)
print("[PASS] CSRF configuration")

client = app.test_client()

response = client.get("/content-studio")
assert response.status_code in (302, 401, 403)

response = client.get("/api/product-studio/config")
assert response.status_code in (302, 401, 403)

response = client.post(
    "/api/product-studio/generate",
    json={}
)
assert response.status_code in (400, 401, 403)

print("[PASS] Basic guest access protection")

assets = [
    "/static/css/studio/product_studio.css",
    "/static/js/studio/product_studio.js",
    "/static/vendor/three/node_modules/three/build/three.module.js",
    "/static/vendor/three/node_modules/three/build/three.core.js"
]

for asset in assets:
    assert client.get(asset).status_code == 200, asset
    print("[PASS] Static asset:", asset)

print("PRODUCT STUDIO INTEGRATION PASSED")
"""

        subprocess.run(
            [sys.executable, "-c", test_code],
            cwd=ROOT,
            check=True,
            timeout=180
        )

    except Exception:

        APP.write_bytes(original_app)

        STRATEGY.write_bytes(original_strategy)

        print(
            "[ROLLBACK] Original application files restored."
        )

        raise

    print("\nIntegration completed successfully.")

    print(
        "URL: http://127.0.0.1:8501/content-studio"
    )


if __name__ == "__main__":

    main()
