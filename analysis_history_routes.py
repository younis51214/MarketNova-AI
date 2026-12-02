from flask import (
    Blueprint,
    jsonify,
    render_template,
    request,
    abort,
    current_app
)

from flask_login import (
    current_user,
    login_required
)

from extensions import db, limiter

from access_control import is_verified_account

from services.analysis_history_service import (
    AnalysisHistoryService
)


history_bp = Blueprint(
    "analysis_history",
    __name__
)


def error_response(message, status):

    return jsonify({

        "success": False,

        "message": message

    }), status


def verify_api_access():

    if not current_user.is_authenticated:

        return error_response(
            "Authentication required.", 401
        )

    if not is_verified_account():

        return error_response(
            "Verified account required.", 403
        )

    return None


@history_bp.get("/analysis-history")
@login_required
@limiter.limit("30 per minute")
def history_dashboard():

    if not is_verified_account():

        abort(403)

    return render_template(
        "modules/analysis_history.html"
    )


@history_bp.get("/api/analysis-history")
@limiter.limit("30 per minute")
def list_history():

    denied = verify_api_access()

    if denied is not None:

        return denied

    try:

        allowed_fields = {

            "page",

            "per_page",

            "feature"
        }

        if not set(request.args).issubset(
            allowed_fields
        ):

            return error_response(
                "Invalid query parameters.", 400
            )

        page = int(
            request.args.get("page", "1")
        )

        per_page = int(
            request.args.get("per_page", "20")
        )

        feature = request.args.get(
            "feature"
        ) or None

        result = AnalysisHistoryService.list_records(

            page=page,

            per_page=per_page,

            feature=feature
        )

        result["storage"] = (
            AnalysisHistoryService.storage_statistics()
        )

        return jsonify(result)

    except ValueError:

        return error_response(
            "Invalid history filters.", 400
        )

    except PermissionError:

        return error_response(
            "Access denied.", 403
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Analysis history listing failed."
        )

        return error_response(
            "Unable to load analysis history.", 500
        )


@history_bp.get(
    "/api/analysis-history/<uuid:public_id>"
)
@limiter.limit("30 per minute")
def history_details(public_id):

    denied = verify_api_access()

    if denied is not None:

        return denied

    try:

        result = AnalysisHistoryService.get_details(
            str(public_id)
        )

        return jsonify(result)

    except LookupError:

        return error_response(
            "Analysis record not found.", 404
        )

    except ValueError:

        return error_response(
            "Invalid history record.", 400
        )

    except PermissionError:

        return error_response(
            "Access denied.", 403
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Analysis history retrieval failed."
        )

        return error_response(
            "Unable to load analysis details.", 500
        )


@history_bp.delete(
    "/api/analysis-history/<uuid:public_id>"
)
@limiter.limit("10 per minute")
def delete_history(public_id):

    denied = verify_api_access()

    if denied is not None:

        return denied

    try:

        result = AnalysisHistoryService.delete(
            str(public_id)
        )

        return jsonify(result)

    except LookupError:

        return error_response(
            "Analysis record not found.", 404
        )

    except ValueError:

        return error_response(
            "Invalid history identifier.", 400
        )

    except PermissionError:

        return error_response(
            "Access denied.", 403
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Analysis history deletion failed."
        )

        return error_response(
            "Unable to delete analysis.", 500
        )


@history_bp.after_request
def secure_response(response):

    response.headers["Cache-Control"] = (
        "no-store, private"
    )

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = (
        "no-referrer"
    )

    response.headers["X-Robots-Tag"] = (
        "noindex, nofollow"
    )

    return response