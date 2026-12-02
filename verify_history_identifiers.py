from app import app

from services.history_integration import (
    HistoryIntegration
)

import business_intelligence_routes as business
import planning_routes as planning
import market_research_routes as research
import strategy_routes as strategy
import final_tools_routes as final


modules = {

    "/api/business-intelligence/": business,

    "/api/planning/": planning,

    "/api/market-research/": research,

    "/api/strategy/": strategy,

    "/api/final-tools/": final
}


adapter = app.url_map.bind("localhost")

passed = 0

failed = 0


for path, feature in (
    HistoryIntegration.FEATURE_ROUTES.items()
):

    try:

        adapter.match(
            path,
            method="POST"
        )

        for prefix, module in modules.items():

            if path.startswith(prefix):

                identifier = path[len(prefix):]

                if identifier not in module.TOOLS:

                    raise ValueError(
                        "Unknown tool identifier."
                    )

                break

        print("[PASS]", feature, path)

        passed += 1

    except Exception as exc:

        print("[FAIL]", feature, str(exc))

        failed += 1


hook_registered = any(

    getattr(fn, "__name__", "")

    == "save_central_analysis_history"

    for fn in app.after_request_funcs.get(None, [])
)


print("=" * 60)

print("Passed:", passed)

print("Failed:", failed)

print("Central History Hook:", hook_registered)

print("=" * 60)


if failed or not hook_registered:

    raise SystemExit(1)


print("ALL CENTRAL HISTORY IDENTIFIERS VERIFIED")