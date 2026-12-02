# ==============================================
# MARKETNOVA AI
# SECURE DATASET ANALYSIS API
# Intelligence Beyond Data
# ==============================================

from functools import wraps

from flask import (
    Blueprint,
    render_template,
    request,
    jsonify,
    current_app,
    redirect,
    url_for
)

from flask_login import current_user

from extensions import db, limiter

from dataset_models import (
    Dataset,
    DatasetAnalysis,
    DatasetExport
)

from services.dataset_service import (
    upload_dataset,
    get_user_datasets,
    get_owned_dataset,
    get_dataset_path,
    get_storage_statistics,
    DatasetError
)

from services.data_processing import (
    load_dataset,
    generate_dataset_summary,
    ProcessingError
)

from services.eda_engine import run_dataset_eda

from services.data_cleaning import (
    clean_dataframe,
    CleaningError
)

from services.statistical_analysis import (
    generate_statistical_report
)

from services.data_visualization import (
    generate_visualizations
)

from services.data_insights import (
    generate_business_insights
)

from services.usage_service import (
    consume_usage,
    get_resource_usage
)

from access_control import (
    can_access_feature,
    access_denied_response
)

import math
import numpy as np


# ==============================================
# DATASET BLUEPRINT
# ==============================================

dataset_bp = Blueprint(
    "dataset",
    __name__
)


# ==============================================
# JSON SAFE CONVERSION
# ==============================================

def json_safe(value):

    if isinstance(value, dict):

        return {
            str(key): json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):

        return [
            json_safe(item)
            for item in value
        ]

    if isinstance(value, np.ndarray):

        return json_safe(value.tolist())

    if isinstance(value, np.generic):

        return json_safe(value.item())

    if isinstance(value, float):

        return (
            value
            if math.isfinite(value)
            else None
        )

    return value


# ==============================================
# API RESPONSE HELPERS
# ==============================================

def success_response(message, **data):

    return jsonify(
        json_safe({
            "success": True,
            "message": message,
            **data
        })
    )


def error_response(message, status=400, **data):

    return jsonify(
        json_safe({
            "success": False,
            "message": message,
            **data
        })
    ), status


# ==============================================
# ACCOUNT SECURITY
# ==============================================

def eligible_user():

    return (
        current_user.is_authenticated
        and current_user.is_active
        and current_user.email_verified
    )


def api_login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if not current_user.is_authenticated:

            return error_response(
                "Please log in to continue.",
                401
            )

        if not eligible_user():

            return error_response(
                "A verified account is required.",
                403
            )

        if not can_access_feature("datasets"):

            return access_denied_response(
                "datasets"
            )

        return function(*args, **kwargs)

    return wrapper


# ==============================================
# DATASET SERIALIZATION
# ==============================================

def serialize_dataset(dataset):

    return {

        "public_id": dataset.public_id,

        "dataset_name": dataset.dataset_name,

        "original_filename":
            dataset.original_filename,

        "file_extension":
            dataset.file_extension,

        "file_size":
            dataset.file_size,

        "row_count":
            dataset.row_count,

        "column_count":
            dataset.column_count,

        "missing_values":
            dataset.missing_values,

        "duplicate_rows":
            dataset.duplicate_rows,

        "data_quality_score":
            dataset.data_quality_score,

        "description":
            dataset.description,

        "status":
            dataset.status,

        "created_at":
            dataset.created_at.isoformat()
            if dataset.created_at
            else None,

        "analyzed_at":
            dataset.analyzed_at.isoformat()
            if dataset.analyzed_at
            else None

    }


# ==============================================
# SECURE USAGE ALLOWANCE
# ==============================================

def reserve_analysis_usage():

    success, message = consume_usage(
        "daily_analyses",
        amount=1
    )

    if success:

        return None

    if message == "Usage limit exceeded.":

        usage = get_resource_usage(
            "daily_analyses"
        )

        return error_response(

            "Daily analysis limit reached. "
            "Upgrade your subscription or wait "
            "until your allowance resets.",

            429,

            error="USAGE_LIMIT_EXCEEDED",

            usage=usage,

            upgrade_url="/pricing",

            usage_url="/usage-limits"

        )

    if message == "Resource unavailable on your plan.":

        return error_response(

            "Analysis is unavailable on your current plan.",

            403,

            error="RESOURCE_UNAVAILABLE",

            upgrade_url="/pricing"

        )

    return error_response(

        "Usage verification is temporarily unavailable.",

        503,

        error="USAGE_SERVICE_UNAVAILABLE"

    )


# ==============================================
# DATASET ANALYZER PAGE
# ==============================================

@dataset_bp.get("/dataset-analyzer")
def dataset_analyzer():

    if not eligible_user():

        return redirect(
            url_for("login")
        )

    if not can_access_feature("datasets"):

        return access_denied_response(
            "datasets"
        )

    return render_template(
        "modules/dataset_analyzer.html"
    )


# ==============================================
# DATASET HISTORY API
# ==============================================

@dataset_bp.get("/api/datasets")
@api_login_required
@limiter.limit("60 per minute")
def dataset_history():

    try:

        datasets = get_user_datasets(
            current_user.id
        )

        storage = get_storage_statistics(
            current_user.id
        )

        return success_response(

            "Dataset history loaded successfully.",

            datasets=[
                serialize_dataset(dataset)
                for dataset in datasets
            ],

            storage=storage

        )

    except Exception:

        current_app.logger.exception(
            "Dataset history loading failed."
        )

        return error_response(
            "Unable to load dataset history.",
            500
        )


# ==============================================
# SECURE DATASET UPLOAD API
# ==============================================

@dataset_bp.post("/api/datasets/upload")
@api_login_required
@limiter.limit("10 per minute")
def dataset_upload():

    try:

        uploaded_file = request.files.get(
            "dataset"
        )

        if uploaded_file is None:

            return error_response(
                "Please select a dataset."
            )

        name = request.form.get(
            "dataset_name",
            ""
        ).strip()

        description = request.form.get(
            "description",
            ""
        ).strip()

        if len(name) > 150:

            return error_response(
                "Dataset name is too long."
            )

        if len(description) > 500:

            return error_response(
                "Dataset description is too long."
            )

        success, dataset, message = upload_dataset(

            current_user.id,

            uploaded_file

        )

        if not success:

            return error_response(message)

        if name:

            dataset.dataset_name = name

        dataset.description = description or None

        db.session.commit()

        return success_response(

            message,

            dataset=serialize_dataset(dataset)

        ), 201

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Dataset upload API failed."
        )

        return error_response(
            "Unable to upload the dataset.",
            500
        )


# ==============================================
# SECURE DATASET ANALYSIS API
# POST REQUEST + USAGE ENFORCEMENT
# ==============================================

@dataset_bp.post(
    "/api/datasets/<public_id>/analysis"
)
@api_login_required
@limiter.limit("10 per minute")
def dataset_analysis(public_id):

    try:

        # VERIFY DATASET OWNERSHIP

        dataset = get_owned_dataset(

            current_user.id,

            public_id

        )

        if dataset is None:

            return error_response(
                "Dataset not found.",
                404
            )

        # VERIFY PRIVATE FILE ACCESS

        path = get_dataset_path(

            current_user.id,

            public_id

        )

        # RELEASE READ TRANSACTION BEFORE
        # INDEPENDENT USAGE COUNTER UPDATE

        db.session.rollback()

        # RESERVE DAILY ANALYSIS ALLOWANCE

        usage_error = reserve_analysis_usage()

        if usage_error is not None:

            return usage_error

        # LOAD DATASET

        dataframe = load_dataset(path)

        # DATASET SUMMARY

        summary = generate_dataset_summary(
            dataframe
        )

        # ADVANCED STATISTICS

        statistics = generate_statistical_report(
            dataframe
        )

        # BUSINESS INTELLIGENCE

        insights = generate_business_insights(
            dataframe
        )

        # VISUALIZATION ENGINE

        visualizations = generate_visualizations(
            dataframe
        )

        # AUTOMATIC EDA ENGINE

        success, eda, message = run_dataset_eda(

            current_user.id,

            public_id

        )

        if not success:

            return error_response(message)

        # RELOAD UPDATED DATASET

        dataset = get_owned_dataset(

            current_user.id,

            public_id

        )

        if dataset is None:

            return error_response(
                "Dataset unavailable.",
                404
            )

        # UPDATED USAGE INFORMATION

        usage = get_resource_usage(
            "daily_analyses"
        )

        return success_response(

            "Dataset analysis completed.",

            dataset=serialize_dataset(dataset),

            summary=summary,

            eda=eda,

            statistics=statistics,

            insights=insights,

            visualizations=visualizations,

            usage=usage

        )

    except (DatasetError, ProcessingError):

        db.session.rollback()

        return error_response(

            "Dataset could not be accessed or processed."

        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Complete dataset analysis failed."
        )

        return error_response(

            "Unable to complete dataset analysis.",

            500

        )


# ==============================================
# DATA CLEANING API
# ==============================================

@dataset_bp.post(
    "/api/datasets/<public_id>/clean"
)
@api_login_required
@limiter.limit("10 per minute")
def dataset_clean(public_id):

    try:

        dataset = get_owned_dataset(

            current_user.id,

            public_id

        )

        if dataset is None:

            return error_response(
                "Dataset not found.",
                404
            )

        if not request.is_json:

            return error_response(

                "JSON cleaning options are required.",

                415

            )

        options = request.get_json(
            silent=True
        )

        if not isinstance(options, dict):

            return error_response(
                "Invalid cleaning configuration."
            )

        path = get_dataset_path(

            current_user.id,

            public_id

        )

        dataframe = load_dataset(path)

        cleaned_dataframe, report = clean_dataframe(

            dataframe,

            options

        )

        return success_response(

            "Dataset cleaning completed. "
            "Original file preserved.",

            report=report

        )

    except (CleaningError, ProcessingError):

        db.session.rollback()

        return error_response(

            "Unable to clean the dataset with these options."

        )

    except DatasetError:

        db.session.rollback()

        return error_response(

            "Dataset not found or unavailable.",

            404

        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Dataset cleaning API failed."
        )

        return error_response(

            "An unexpected cleaning error occurred.",

            500

        )


# ==============================================
# PRIVATE RESPONSE SECURITY
# ==============================================

@dataset_bp.after_request
def secure_dataset_response(response):

    response.headers["Cache-Control"] = (
        "no-store, no-cache, must-revalidate, private"
    )

    response.headers["Pragma"] = "no-cache"

    response.headers["Expires"] = "0"

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    response.headers["Referrer-Policy"] = (
        "no-referrer"
    )

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["X-Robots-Tag"] = (
        "noindex, nofollow"
    )

    return response


# ==============================================
# END OF SECURE DATASET API
# ==============================================


# MARKETNOVA_DATASET_HISTORY_V1

from services.dataset_history_service import (
    DatasetHistoryService
)


@dataset_bp.after_request
def save_dataset_analysis_history(response):

    if request.endpoint != "dataset.dataset_analysis":

        return response

    if request.method != "POST":

        return response

    if response.status_code != 200:

        return response

    if not response.is_json:

        return response

    if not eligible_user():

        return response

    result = None

    try:

        result = response.get_json(silent=True)

        if not isinstance(result, dict):

            return response

        if result.get("success") is not True:

            return response

        if "history" in result:

            return response

        dataset_id = (
            request.view_args or {}
        ).get("public_id")

        if not isinstance(dataset_id, str):

            return response

        updated = DatasetHistoryService.attach_history(

            result=result,

            dataset_id=dataset_id
        )

        response.set_data(
            current_app.json.dumps(updated)
        )

    except Exception:

        db.session.rollback()

        current_app.logger.warning(
            "Dataset history integration failed."
        )

        if isinstance(result, dict):

            result["history"] = {

                "saved": False,

                "message":
                    "Analysis completed, but history could not be saved."
            }

            response.set_data(
                current_app.json.dumps(result)
            )

    return response

