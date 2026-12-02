from flask import (
    Blueprint,
    request,
    jsonify,
    render_template,
    abort,
    current_app
)

from flask_login import current_user, login_required

from extensions import limiter

from access_control import (
    is_verified_account,
    can_access_feature
)

from services.usage_service import consume_usage

from services.intelligence.competitor_intelligence_engine import (
    CompetitorIntelligenceEngine
)

from services.intelligence.customer_intelligence_engine import (
    CustomerIntelligenceEngine
)

from services.intelligence.seo_intelligence_engine import (
    SEOIntelligenceEngine
)


research_bp = Blueprint("market_research", __name__)


TOOLS = {

    "competitor-intelligence": {

        "feature": "competitors",

        "title": "Competitor Intelligence",

        "engine": CompetitorIntelligenceEngine,

        "sample": {
            "own_revenue": 25000,
            "competitor_revenue": 40000,
            "own_spend": 5000,
            "competitor_spend": 7000,
            "own_price": 120,
            "competitor_price": 100
        }
    },

    "customer-intelligence": {

        "feature": "customers",

        "title": "Customer Intelligence",

        "engine": CustomerIntelligenceEngine,

        "sample": {
            "starting_customers": 1000,
            "ending_customers": 1100,
            "new_customers": 250,
            "acquisition_spend": 5000,
            "average_order_value": 50,
            "annual_purchase_frequency": 3,
            "customer_lifespan_years": 2
        }
    },

    "seo-intelligence": {

        "feature": "seo",

        "title": "SEO Intelligence",

        "engine": SEOIntelligenceEngine,

        "sample": {
            "impressions": 100000,
            "clicks": 4500,
            "organic_sessions": 4000,
            "organic_conversions": 120,
            "average_position": 8.5,
            "organic_revenue": 12000,
            "seo_spend": 2000
        }
    }
}


def error(message, status):

    return jsonify({
        "success": False,
        "message": message
    }), status


def render_tool(name):

    tool = TOOLS[name]

    if not is_verified_account():
        abort(403)

    if not can_access_feature(tool["feature"]):
        abort(403)

    return render_template(
        "modules/market_research.html",
        tool_name=name,
        tool_title=tool["title"],
        schema=tool["engine"].SCHEMA,
        sample=tool["sample"]
    )


@research_bp.get("/competitor-intelligence")
@login_required
@limiter.limit("30 per minute")
def competitor_intelligence():

    return render_tool("competitor-intelligence")


@research_bp.get("/customer-intelligence")
@login_required
@limiter.limit("30 per minute")
def customer_intelligence():

    return render_tool("customer-intelligence")


@research_bp.get("/seo-intelligence")
@login_required
@limiter.limit("30 per minute")
def seo_intelligence():

    return render_tool("seo-intelligence")


@research_bp.post("/api/market-research/<tool_name>")
@limiter.limit("5 per minute")
def analyze(tool_name):

    if not current_user.is_authenticated:
        return error("Authentication required.", 401)

    if not is_verified_account():
        return error("Verified account required.", 403)

    tool = TOOLS.get(tool_name)

    if tool is None:
        return error("Unknown intelligence tool.", 404)

    if not can_access_feature(tool["feature"]):
        return error("Subscription upgrade required.", 403)

    if not request.is_json:
        return error("JSON request required.", 415)

    if request.content_length and request.content_length > 8192:
        return error("Request too large.", 413)

    try:

        result = tool["engine"].analyze(
            request.get_json(silent=True)
        )

    except ValueError as exc:

        return error(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Market research calculation failed."
        )

        return error("Analysis unavailable.", 500)

    try:

        allowed, message = consume_usage(
            "daily_analyses",
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":
                return error("Daily analysis limit reached.", 429)

            if message == "Resource unavailable on your plan.":
                return error("Analysis unavailable on your plan.", 403)

            return error("Usage verification unavailable.", 503)

        return jsonify(result)

    except Exception:

        current_app.logger.exception(
            "Market research usage verification failed."
        )

        return error("Unable to complete analysis.", 503)


@research_bp.after_request
def protect_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response