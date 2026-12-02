from unittest.mock import patch

from services.history_integration import (
    HistoryIntegration
)


assert len(
    HistoryIntegration.FEATURE_ROUTES
) == 14

print("[PASS] Fourteen additional feature mappings.")


for route, feature in (
    HistoryIntegration.FEATURE_ROUTES.items()
):

    assert (
        HistoryIntegration.resolve_feature(route)
        == feature
    )

print("[PASS] Feature route resolution.")


assert HistoryIntegration.resolve_feature(
    "/api/unknown"
) is None

print("[PASS] Unknown route ignored.")


with patch(

    "services.history_integration."
    "AutomaticHistoryService.attach_history"

) as save:

    failed = {

        "success": False,

        "message": "Invalid analysis."
    }

    result = HistoryIntegration.process_result(

        "analytics",

        failed
    )

    assert result == failed

    save.assert_not_called()

    print("[PASS] Failed analysis not saved.")


with patch(

    "services.history_integration."
    "AutomaticHistoryService.attach_history"

) as save:

    existing = {

        "success": True,

        "history": {
            "saved": True
        }
    }

    result = HistoryIntegration.process_result(

        "analytics",

        existing
    )

    assert result == existing

    save.assert_not_called()

    print("[PASS] Duplicate saving prevented.")


with patch(

    "services.history_integration."
    "AutomaticHistoryService.attach_history"

) as save:

    payload = {

        "success": True,

        "metrics": {

            "revenue": 25000
        }
    }

    save.return_value = {

        **payload,

        "history": {
            "saved": True
        }
    }

    result = HistoryIntegration.process_result(

        "health-score",

        payload
    )

    assert result["history"]["saved"]

    save.assert_called_once_with(

        feature="health-score",

        result=payload,

        dataset_id=None
    )

    print("[PASS] Successful analysis forwarded to history.")


print("=" * 60)

print("CENTRAL HISTORY UNIT TESTS PASSED")

print("=" * 60)