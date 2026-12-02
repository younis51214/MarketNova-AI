import json

from unittest.mock import patch

from services.dataset_history_service import (
    DatasetHistoryService
)


DATASET_ID = "test-dataset-001"


sample = {

    "success": True,

    "dataset": {

        "public_id": DATASET_ID,

        "dataset_name": "Marketing Performance",

        "file_extension": "csv",

        "file_size": 15000,

        "row_count": 365,

        "column_count": 7,

        "missing_values": 0,

        "duplicate_rows": 0,

        "data_quality_score": 100,

        "status": "analyzed"
    },

    "summary": {

        "preview": [

            {"private_data": "example"}
        ]
    },

    "eda": {

        "raw_data": [1, 2, 3]
    },

    "visualizations": {

        "large_chart": "example"
    },

    "statistics": {},

    "insights": []
}


snapshot = DatasetHistoryService.build_snapshot(

    sample,

    DATASET_ID
)


assert snapshot["success"] is True

assert snapshot["dataset"]["row_count"] == 365

assert snapshot["dataset"]["column_count"] == 7

assert snapshot["summary"]["data_quality_score"] == 100


print("[PASS] Dataset summary generated.")


assert "eda" not in snapshot

assert "visualizations" not in snapshot

assert "preview" not in snapshot["summary"]

assert "private_data" not in json.dumps(snapshot)


print("[PASS] Raw dataset and chart payload excluded.")


serialized = json.dumps(

    snapshot,

    allow_nan=False
)


assert len(serialized.encode("utf-8")) < 16384


print("[PASS] Compact JSON storage verified.")


try:

    DatasetHistoryService.build_snapshot(

        sample,

        "different-dataset"
    )

except ValueError:

    print("[PASS] Dataset identifier mismatch rejected.")

else:

    raise AssertionError(
        "Dataset identifier validation failed."
    )


failed = {"success": False}


assert DatasetHistoryService.attach_history(

    failed,

    DATASET_ID

) == failed


print("[PASS] Failed analysis ignored.")


with patch(

    "services.dataset_history_service."
    "AutomaticHistoryService.attach_history"

) as saver:

    saver.return_value = {

        **snapshot,

        "history": {

            "saved": True,

            "public_id": "history-test-001",

            "title": "Dataset Analysis",

            "url": "/analysis-history"
        }
    }

    result = DatasetHistoryService.attach_history(

        sample,

        DATASET_ID
    )

    assert result["history"]["saved"] is True

    assert result["visualizations"] == sample["visualizations"]

    assert result["eda"] == sample["eda"]

    saver.assert_called_once_with(

        feature="datasets",

        result=snapshot,

        dataset_id=DATASET_ID
    )

    print("[PASS] Successful analysis forwarded to history.")

    print("[PASS] Original dashboard response preserved.")

    DatasetHistoryService.attach_history(

        result,

        DATASET_ID
    )

    assert saver.call_count == 1

    print("[PASS] Duplicate saving within response prevented.")


with patch(

    "services.dataset_history_service."
    "AutomaticHistoryService.attach_history"

) as saver:

    saver.return_value = {

        **snapshot,

        "history": {

            "saved": False,

            "message": "History storage unavailable."
        }
    }

    result = DatasetHistoryService.attach_history(

        sample,

        DATASET_ID
    )

    assert result["success"] is True

    assert result["history"]["saved"] is False

    print("[PASS] History failure preserves successful analysis.")


print("=" * 60)

print("ALL DATASET HISTORY TESTS PASSED")

print("=" * 60)