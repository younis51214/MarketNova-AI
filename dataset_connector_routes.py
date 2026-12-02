from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from flask_login import current_user

from extensions import limiter

from access_control import (
    is_verified_account,
    can_access_feature
)

from services.dataset_service import (
    get_owned_dataset,
    get_dataset_path,
    DatasetError
)

from services.data_processing import (
    load_dataset,
    ProcessingError
)

from services.intelligence.dataset_connector import (
    DatasetConnector
)


dataset_connector_bp = Blueprint(
    "dataset_connector",
    __name__
)


def error(message, status=400):

    return jsonify({
        "success": False,
        "message": message
    }), status


@dataset_connector_bp.post(
    "/api/dataset-connector/inspect"
)
@limiter.limit("10 per minute")
def inspect_dataset():

    if not current_user.is_authenticated:

        return error(
            "Authentication required.",
            401
        )

    if not is_verified_account():

        return error(
            "Verified account required.",
            403
        )

    if not can_access_feature("datasets"):

        return error(
            "Dataset access unavailable.",
            403
        )

    if not request.is_json:

        return error(
            "JSON request required.",
            415
        )

    if (
        request.content_length
        and request.content_length > 16384
    ):

        return error(
            "Request too large.",
            413
        )

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):

        return error("Invalid request.")

    allowed_fields = {
        "dataset_id",
        "feature",
        "mapping"
    }

    if set(payload) - allowed_fields:

        return error(
            "Unsupported request fields."
        )

    dataset_id = payload.get("dataset_id")

    feature = payload.get("feature")

    mapping = payload.get("mapping")

    if (
        not isinstance(dataset_id, str)
        or not 1 <= len(dataset_id) <= 64
    ):

        return error(
            "Invalid dataset identifier."
        )

    if (
        not isinstance(feature, str)
        or feature not in
        DatasetConnector.REQUIRED_METRICS
    ):

        return error(
            "Unsupported intelligence tool."
        )

    if not can_access_feature(feature):

        return error(
            "Subscription upgrade required.",
            403
        )

    if mapping is not None:

        if not isinstance(mapping, dict):

            return error(
                "Invalid column mapping."
            )

        if len(mapping) > 7:

            return error(
                "Too many mapped columns."
            )

        if any(
            not isinstance(value, str)
            or not 1 <= len(value) <= 500
            for value in mapping.values()
        ):

            return error(
                "Invalid mapped column."
            )

    try:

        dataset = get_owned_dataset(
            current_user.id,
            dataset_id
        )

        if dataset is None:

            return error(
                "Dataset not found.",
                404
            )

        if dataset.user_id != current_user.id:

            return error(
                "Dataset not found.",
                404
            )

        path = get_dataset_path(
            current_user.id,
            dataset_id
        )

        dataframe = load_dataset(path)

        result = DatasetConnector.inspect(
            dataframe,
            mapping
        )

        compatibility = result[
            "compatibility"
        ][feature]

        result["dataset_id"] = dataset_id

        result["dataset_name"] = (
            dataset.dataset_name
        )

        result["feature"] = feature

        result["columns"] = [
            str(column)
            for column in dataframe.columns
        ]

        result["import_allowed"] = bool(

            compatibility["compatible"]

            and not result["review_required"]
        )

        return jsonify(result)

    except DatasetError:

        return error(
            "Dataset unavailable.",
            404
        )

    except ProcessingError:

        return error(
            "Dataset could not be processed.",
            422
        )

    except ValueError:

        return error(
            "Invalid dataset or column mapping.",
            422
        )

    except Exception:

        current_app.logger.exception(
            "Dataset connector inspection failed."
        )

        return error(
            "Dataset inspection unavailable.",
            500
        )


@dataset_connector_bp.after_request
def secure_connector_response(response):

    response.headers["Cache-Control"] = (
        "no-store, private"
    )

    response.headers[
        "X-Content-Type-Options"
    ] = "nosniff"

    response.headers[
        "X-Frame-Options"
    ] = "DENY"

    response.headers[
        "Referrer-Policy"
    ] = "no-referrer"

    return response