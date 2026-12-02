# ==============================================
# MARKETNOVA AI
# USAGE MONITORING DASHBOARD
# ==============================================

from flask import (
    Blueprint,
    render_template,
    make_response,
    abort,
    current_app
)

from flask_login import login_required

from extensions import limiter

from access_control import (
    is_verified_account,
    get_current_plan_information
)

from services.usage_service import (
    get_usage_summary,
    get_usage_history
)


usage_bp = Blueprint(
    "usage_dashboard",
    __name__
)


RESOURCE_LABELS = {
    "daily_analyses": "Daily Analyses",
    "monthly_ai_requests": "Monthly AI Requests",
    "monthly_report_exports": "Monthly Report Exports"
}


RESOURCE_DESCRIPTIONS = {
    "daily_analyses":
        "Track your daily intelligence analysis usage.",

    "monthly_ai_requests":
        "Monitor your monthly AI assistant requests.",

    "monthly_report_exports":
        "Track your monthly business report exports."
}


# ==============================================
# USAGE DASHBOARD ROUTE
# ==============================================

@usage_bp.get("/usage-limits")
@login_required
@limiter.limit("30 per minute")
def usage_limits():

    if not is_verified_account():
        abort(403)

    try:

        plan = get_current_plan_information()

        summary = get_usage_summary()

        history = get_usage_history(
            limit=30
        )

        if not isinstance(summary, dict):
            raise RuntimeError(
                "Usage summary unavailable."
            )

        resources = summary.get("resources")

        if not isinstance(resources, dict):
            raise RuntimeError(
                "Invalid usage summary."
            )

        usage_cards = []

        for resource, label in RESOURCE_LABELS.items():

            data = resources.get(resource)

            if not isinstance(data, dict):
                raise RuntimeError(
                    "Resource usage unavailable."
                )

            unlimited = data.get("unlimited") is True

            limit = (
                0 if unlimited
                else max(0, int(data["limit"]))
            )

            used = max(
                0,
                int(data["used"])
            )

            remaining = max(
                0,
                limit - used
            )

            percentage = (
                min(100, round(used / limit * 100, 2))
                if limit > 0
                else 0
            )

            usage_cards.append({

                "resource": resource,

                "label": label,

                "description":
                    RESOURCE_DESCRIPTIONS[resource],

                "used": used,

                "limit": limit,

                "unlimited": unlimited,

                "remaining": remaining,

                "percentage": percentage,

                "available": unlimited or limit > 0,

                "limit_reached":
                    limit > 0 and used >= limit,

                "reset_at":
                    data.get("reset_at"),

                "period_type":
                    data.get("period_type")

            })

        response = make_response(
            render_template(
                "usage_limits.html",
                plan=plan,
                usage_cards=usage_cards,
                usage_history=history,
                resource_labels=RESOURCE_LABELS,
                timezone="UTC"
            )
        )

    except Exception:

        current_app.logger.exception(
            "Unable to load usage dashboard."
        )

        response = make_response(
            "Usage information is temporarily unavailable.",
            503
        )

    # SECURITY HEADERS

    response.headers["Cache-Control"] = (
        "no-store, private"
    )

    response.headers["Pragma"] = "no-cache"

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


# ==============================================
# END OF USAGE DASHBOARD ROUTES
# ==============================================