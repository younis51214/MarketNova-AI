from flask import (
    Blueprint,
    jsonify,
    render_template,
    request,
    abort,
    current_app
)

from flask_login import current_user, login_required

from extensions import db, limiter

from access_control import (
    is_verified_account,
    can_access_feature
)

from services.usage_service import consume_usage

from services.dataset_service import (
    get_owned_dataset,
    get_dataset_path
)

from services.data_processing import load_dataset

from services.intelligence.forecast_mapping import ForecastMapping

from services.intelligence.advanced_forecast_engine import (
    AdvancedForecastEngine
)


prediction_bp = Blueprint("prediction", __name__)


def error_response(message, status):

    return jsonify({
        "success": False,
        "message": message
    }), status


def access_error():

    if not current_user.is_authenticated:
        return error_response(
            "Authentication required.", 401
        )

    if not is_verified_account():
        return error_response(
            "Verified account required.", 403
        )

    if not can_access_feature("predictions"):
        return error_response(
            "Predictive Intelligence requires an eligible plan.",
            403
        )

    return None


def load_owned_dataframe(dataset_id):

    if (
        not isinstance(dataset_id, str)
        or not 1 <= len(dataset_id) <= 64
    ):
        raise ValueError("Invalid dataset identifier.")

    dataset = get_owned_dataset(
        current_user.id,
        dataset_id
    )

    if dataset is None:
        raise FileNotFoundError

    if dataset.user_id != current_user.id:
        raise FileNotFoundError

    path = get_dataset_path(
        current_user.id,
        dataset_id
    )

    if path is None:
        raise FileNotFoundError

    db.session.rollback()

    return load_dataset(path)


@prediction_bp.get("/predictive-intelligence")
@login_required
@limiter.limit("30 per minute")
def prediction_dashboard():

    if not is_verified_account():
        abort(403)

    if not can_access_feature("predictions"):
        abort(403)

    return render_template(
        "modules/predictive_market_radar.html",
        countries=market_radar.COUNTRIES,
        currencies=market_radar.CURRENCIES
    )


@prediction_bp.post("/api/intelligence/forecast-columns")
@limiter.limit("10 per minute")
def forecast_columns():

    denied = access_error()

    if denied is not None:
        return denied

    if not request.is_json:
        return error_response(
            "JSON content required.", 415
        )

    if request.content_length is None:
        return error_response(
            "Content length required.", 411
        )

    if request.content_length > 4096:
        return error_response(
            "Request too large.", 413
        )

    payload = request.get_json(silent=True)

    if (
        not isinstance(payload, dict)
        or set(payload) != {"dataset_id"}
    ):
        return error_response(
            "Invalid request fields.", 400
        )

    try:

        dataframe = load_owned_dataframe(
            payload["dataset_id"]
        )

        result = ForecastMapping.inspect(
            dataframe
        )

        return jsonify(result)

    except FileNotFoundError:

        return error_response(
            "Dataset not found.", 404
        )

    except ValueError:

        return error_response(
            "Unable to inspect dataset columns.", 422
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Forecast column inspection failed."
        )

        return error_response(
            "Unable to inspect dataset.", 500
        )


@prediction_bp.post("/api/intelligence/forecast")
@limiter.limit("5 per minute")
def generate_forecast():

    denied = access_error()

    if denied is not None:
        return denied

    if not request.is_json:
        return error_response(
            "JSON content required.", 415
        )

    if request.content_length is None:
        return error_response(
            "Content length required.", 411
        )

    if request.content_length > 4096:
        return error_response(
            "Request too large.", 413
        )

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return error_response(
            "Invalid request.", 400
        )

    required = {"dataset_id", "horizon"}

    allowed_fields = required | {
        "date_column",
        "revenue_column"
    }

    if (
        not required.issubset(payload)
        or not set(payload).issubset(allowed_fields)
    ):
        return error_response(
            "Invalid request fields.", 400
        )

    horizon = payload["horizon"]

    if (
        type(horizon) is not int
        or horizon not in AdvancedForecastEngine.ALLOWED_HORIZONS
    ):
        return error_response(
            "Select a 7, 14, 30, 60 or 90-day forecast.",
            400
        )

    try:

        dataframe = load_owned_dataframe(
            payload["dataset_id"]
        )

        mapping = ForecastMapping.resolve(

            dataframe,

            date_column=payload.get("date_column"),

            revenue_column=payload.get("revenue_column")
        )

        prediction = AdvancedForecastEngine.forecast(

            dataframe,

            mapping["date"],

            mapping["revenue"],

            horizon=horizon
        )

        if prediction.get("status") != "completed":

            return error_response(
                "Forecast could not be completed.", 422
            )

        trend = dict(prediction["trend"])

        history = prediction["historical"]

        trend["recent_7_days"] = round(

            sum(
                row["actual_value"]
                for row in history[-7:]
            ),

            2
        )

        trend["previous_7_days"] = round(

            sum(
                row["actual_value"]
                for row in history[-14:-7]
            ),

            2
        )

        allowed, message = consume_usage(
            "daily_analyses",
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":

                return error_response(
                    "Daily analysis limit reached.", 429
                )

            if message == "Resource unavailable on your plan.":

                return error_response(
                    "Analysis unavailable on your plan.", 403
                )

            return error_response(
                "Usage verification unavailable.", 503
            )

        return jsonify(AutomaticHistoryService.attach_history('predictions', {

            "success": True,

            "prediction": prediction,

            "trend": trend,

            "mapping": mapping,

            "dataset_id": payload["dataset_id"],

            "currency_note":
                "Values use the original dataset currency."
        }, dataset_id=payload["dataset_id"]))

    except FileNotFoundError:

        return error_response(
            "Dataset not found.", 404
        )

    except ValueError:

        return error_response(
            "Check selected columns, revenue values and at least 60 continuous historical days.",
            422
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Predictive intelligence request failed."
        )

        return error_response(
            "Unable to generate forecast.", 500
        )


@prediction_bp.after_request
def protect_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response

# MARKETNOVA_AUTOMATIC_HISTORY_V1
from services.automatic_history_service import AutomaticHistoryService


# MARKETNOVA_PREDICTIVE_RADAR_V1

from flask import request, current_app
from datetime import datetime, timezone

from services import predictive_market_radar as market_radar

from services.usage_service import consume_usage


@prediction_bp.post("/api/intelligence/market-radar")
@limiter.limit("3 per minute")
def generate_market_radar():

    denied = access_error()

    if denied is not None:
        return denied

    if not can_access_feature("ai-assistant"):
        return error_response(
            "AI research requires an eligible plan.", 403
        )

    if not request.is_json:
        return error_response("JSON content required.", 415)

    if request.content_length and request.content_length > 4096:
        return error_response("Request too large.", 413)

    try:

        data = market_radar.validate_inputs(
            request.get_json(silent=True)
        )

    except ValueError as exc:

        return error_response(str(exc), 400)

    if not market_radar.available(data["live"]):

        return error_response(
            "Selected research provider is unavailable. "
            "Try general AI assessment.", 503
        )

    try:

        allowed, message = consume_usage(
            "monthly_ai_requests", amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":
                return error_response(
                    "Monthly AI allowance reached.", 429
                )

            if message == "Resource unavailable on your plan.":
                return error_response(message, 403)

            return error_response(
                "Usage verification unavailable.", 503
            )

        report = market_radar.generate(data)

        if report is None:

            return error_response(
                "AI research could not be completed. "
                "If live research is enabled, try general assessment.",
                503
            )

        return jsonify({
            "success": True,
            "context": data,
            "report": report,
            "generated_at": datetime.now(timezone.utc).isoformat()
        })

    except Exception:

        current_app.logger.exception(
            "Predictive market radar failed."
        )

        return error_response(
            "Unable to complete market intelligence.", 500
        )


@prediction_bp.after_app_request
def radar_page_referrer_policy(response):

    if request.path == "/predictive-intelligence":
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store, private"

    return response
