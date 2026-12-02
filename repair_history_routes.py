import ast
import shutil

from pathlib import Path
from datetime import datetime

from app import app

from services.history_integration import (
    HistoryIntegration
)


path = Path("services/history_integration.py")

source = path.read_text(encoding="utf-8")

old = "/api/business-intelligence/health-score"

new = "/api/business-intelligence/business-health"


if old in source:

    updated = source.replace(old, new)

elif new in source:

    updated = source

else:

    raise RuntimeError(
        "Business Health mapping not recognized."
    )


ast.parse(updated)


backup = Path("instance/backups") / (

    "history_route_repair_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)

backup.mkdir(
    parents=True,
    exist_ok=False
)


shutil.copy2(
    path,
    backup / path.name
)


path.write_text(
    updated,
    encoding="utf-8"
)


print("[PASS] Business Health API mapping corrected.")

print("Backup:", backup)


routes = dict(
    HistoryIntegration.FEATURE_ROUTES
)

if old in routes:

    routes[new] = routes.pop(old)


adapter = app.url_map.bind("localhost")

passed = 0

failed = 0


print("\nREGISTERED BLUEPRINTS")

for name in app.blueprints:

    print(name)


print("\nAPI ROUTE VERIFICATION")


for route, feature in routes.items():

    try:

        endpoint, arguments = adapter.match(

            route,

            method="POST"
        )

        print("[PASS]", feature, route)

        passed += 1

    except Exception:

        print("[FAIL]", feature, route)

        failed += 1


print("=" * 60)

print("Passed:", passed)

print("Failed:", failed)

print("=" * 60)


if failed:

    print("Additional route registration repair required.")

else:

    print("ALL HISTORY API PATHS REGISTERED")