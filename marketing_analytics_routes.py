# MARKETNOVA AI - MARKETING ANALYTICS ROUTES

from flask import (
    Blueprint,
    render_template,
    abort
)

from flask_login import login_required

from extensions import limiter

from access_control import (
    is_verified_account,
    can_access_feature
)


marketing_analytics_bp = Blueprint(

    "marketing_analytics",

    __name__

)


@marketing_analytics_bp.get("/marketing-analytics")
@login_required
@limiter.limit("30 per minute")
def marketing_analytics():

    if not is_verified_account():

        abort(403)

    if not can_access_feature("analytics"):

        abort(403)

    return render_template(

        "modules/marketing_analytics.html"

    )


@marketing_analytics_bp.after_request
def protect_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response