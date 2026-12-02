from uuid import uuid4

from sqlalchemy import inspect

from app import app

from extensions import db

from services.analysis_history_service import (
    AnalysisHistoryService
)

from services.automatic_history_service import (
    AutomaticHistoryService
)


with app.app_context():

    inspector = inspect(db.engine)

    assert "analysis_history" in inspector.get_table_names()

    print("[PASS] History database table exists.")

    columns = {

        column["name"]

        for column in inspector.get_columns(
            "analysis_history"
        )
    }

    assert {

        "public_id",
        "user_id",
        "feature",
        "result_json",
        "result_size",
        "created_at"

    }.issubset(columns)

    print("[PASS] Required database columns.")

    foreign_keys = inspector.get_foreign_keys(
        "analysis_history"
    )

    assert any(

        key["referred_table"] == "users"

        and "user_id" in key["constrained_columns"]

        for key in foreign_keys
    )

    print("[PASS] User ownership foreign key.")

    app.jinja_env.get_template(
        "modules/analysis_history.html"
    )

    print("[PASS] History template compilation.")


with app.test_client() as client:

    response = client.get(
        "/analysis-history"
    )

    assert response.status_code in (
        302, 401, 403
    )

    print("[PASS] Guest dashboard access blocked.")

    response = client.get(
        "/api/analysis-history"
    )

    assert response.status_code in (
        401, 403
    )

    print("[PASS] Guest history listing blocked.")

    record_id = str(uuid4())

    response = client.get(

        "/api/analysis-history/"

        + record_id
    )

    assert response.status_code in (
        401, 403
    )

    print("[PASS] Guest history details blocked.")

    response = client.delete(

        "/api/analysis-history/"

        + record_id
    )

    assert response.status_code in (
        400, 401, 403
    )

    print("[PASS] Unauthorized deletion blocked.")


with app.test_request_context("/"):

    try:

        AnalysisHistoryService.require_account()

    except PermissionError:

        print("[PASS] Service authentication enforced.")

    else:

        raise AssertionError(
            "Guest service access accepted."
        )


failed = {

    "success": False,

    "message": "Invalid dataset."
}

result = AutomaticHistoryService.attach_history(

    "analytics",

    failed
)

assert result == failed

assert "history" not in result

print("[PASS] Failed analyses are not saved.")


assert len(
    AutomaticHistoryService.TITLES
) == 17

print("[PASS] All 17 history feature titles configured.")


print("=" * 60)

print("ANALYSIS HISTORY BASIC TESTS PASSED")

print("=" * 60)