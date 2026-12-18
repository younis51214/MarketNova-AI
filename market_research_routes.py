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

    if not is_verified_account():
        abort(403)

    if not can_access_feature("competitors"):
        abort(403)

    return render_template(
        "modules/live_competitor_intelligence.html",
        countries=live_competitors.COUNTRIES
    )


@research_bp.get("/customer-intelligence")
@login_required
@limiter.limit("30 per minute")
def customer_intelligence():


    from flask import abort, render_template
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature

    if not current_user.is_authenticated:
        abort(401)

    if not is_verified_account():
        abort(403)

    if not can_access_feature("customers"):
        abort(403)

    return render_template("modules/customer_decision_twin.html")



@research_bp.get("/seo-intelligence")
@login_required
@limiter.limit("30 per minute")
def seo_intelligence():


    from flask import abort, render_template
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature

    if not current_user.is_authenticated:
        abort(401)

    if not is_verified_account():
        abort(403)

    if not can_access_feature("seo"):
        abort(403)

    return render_template("modules/seo_command_center.html")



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

# MARKETNOVA_LIVE_COMPETITORS_V1

from flask import request, jsonify, abort, current_app
from datetime import datetime, timezone

from services import live_competitor_intelligence as live_competitors

from services.usage_service import consume_usage


@research_bp.post("/api/market-competitors/<action>")
@limiter.limit("5 per minute")
def live_competitor_research(action):

    if not current_user.is_authenticated:
        return error("Authentication required.", 401)

    if not is_verified_account():
        return error("Verified account required.", 403)

    if not can_access_feature("competitors"):
        return error("Competitor Intelligence requires an eligible plan.", 403)

    if not can_access_feature("ai-assistant"):
        return error("AI research requires an eligible plan.", 403)

    if action not in ("discover", "profile"):
        return error("Unknown research action.", 404)

    if not request.is_json:
        return error("JSON content required.", 415)

    if request.content_length and request.content_length > 8192:
        return error("Request too large.", 413)

    raw = request.get_json(silent=True)

    if not isinstance(raw, dict):
        return error("Invalid research request.", 400)

    try:

        if action == "discover":

            context = live_competitors.validate_discovery(raw)

        else:

            context = live_competitors.read_token(
                raw.get("token"),
                current_user.id
            )

    except ValueError as exc:

        return error(str(exc), 400)

    if not live_competitors.available():

        return error(
            "Live competitor research provider is unavailable.",
            503
        )

    try:

        allowed, message = consume_usage(
            "monthly_ai_requests",
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":
                return error("Monthly AI allowance reached.", 429)

            if message == "Resource unavailable on your plan.":
                return error(message, 403)

            return error("Usage verification unavailable.", 503)

        if action == "discover":

            report = live_competitors.discover(
                context,
                current_user.id
            )

        else:

            report = live_competitors.profile(context)

        if report is None:

            return error(
                "Live research could not be completed. "
                "Please try again shortly.",
                503
            )

        return jsonify({
            "success": True,
            "report": report,
            "generated_at": datetime.now(timezone.utc).isoformat()
        })

    except Exception:

        current_app.logger.exception(
            "Competitor intelligence research failed."
        )

        return error("Unable to complete competitor research.", 500)


@research_bp.after_app_request
def protect_live_competitor_response(response):

    if request.path == "/competitor-intelligence":

        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store, private"

    elif request.path.startswith("/api/market-competitors/"):

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "no-referrer"

    return response


# MARKETNOVA_CUSTOMER_TWIN_V1

@research_bp.post("/api/customer-decision-twin/<action>")
@limiter.limit("5 per minute")
def customer_twin_api(action):

    from flask import request, jsonify, current_app
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature
    from services.usage_service import consume_usage
    from services import customer_decision_twin as engine

    def failure(message, status):

        return jsonify({
            "success": False,
            "message": message
        }), status

    if not current_user.is_authenticated:
        return failure("Authentication required.", 401)

    if not is_verified_account():
        return failure("Verified account required.", 403)

    if not can_access_feature("customers"):
        return failure("Eligible subscription required.", 403)

    if action not in ("simulate", "ai"):
        return failure("Unknown simulation action.", 404)

    if not request.is_json:
        return failure("JSON content required.", 415)

    if request.content_length and request.content_length > 24000:
        return failure("Request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Invalid request.", 400)

    ai = action == "ai"

    if ai:

        if not can_access_feature("ai-assistant"):
            return failure("AI simulation requires an eligible plan.", 403)

        if data.get("consent") is not True:
            return failure("AI data-sharing permission required.", 400)

    try:

        profile = data.get("profile")

        engine.validate(profile)

        allowed, message = consume_usage(
            "monthly_ai_requests" if ai else "daily_analyses",
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":
                return failure(message, 429)

            if message == "Resource unavailable on your plan.":
                return failure(message, 403)

            return failure("Usage verification unavailable.", 503)

        report = engine.generate(profile, ai=ai)

        return jsonify({
            "success": True,
            "report": report
        })

    except ValueError as exc:

        return failure(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Customer decision simulation failed."
        )

        return failure("Unable to complete simulation.", 500)


@research_bp.after_request
def protect_customer_twin(response):

    from flask import request

    if (
        request.path == "/customer-intelligence"
        or request.path.startswith("/api/customer-decision-twin/")
    ):

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

    return response



# MARKETNOVA_SEO_COMMAND_V1

@research_bp.post("/api/seo-command/<action>")
@limiter.limit("5 per minute")
def seo_command_api(action):

    from flask import request, jsonify, current_app
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature
    from services.usage_service import consume_usage
    from services import seo_command_center as engine

    def failure(message, status):

        return jsonify({
            "success": False,
            "message": message
        }), status

    if not current_user.is_authenticated:
        return failure("Authentication required.", 401)

    if not is_verified_account():
        return failure("Verified account required.", 403)

    if not can_access_feature("seo"):
        return failure("Eligible subscription required.", 403)

    if action not in ("scan", "performance", "assist", "research"):
        return failure("Unknown SEO action.", 404)

    if not request.is_json:
        return failure("JSON content required.", 415)

    if request.content_length and request.content_length > 32000:
        return failure("Request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Invalid request.", 400)

    ai = action in ("assist", "research")

    if ai:

        if not can_access_feature("ai-assistant"):
            return failure("AI assistance requires an eligible plan.", 403)

        if data.get("consent") is not True:
            return failure("AI data-sharing permission required.", 400)

    try:

        if action in ("scan", "performance"):

            url = engine.normalize_url(data.get("url"))

            if action == "performance":

                strategy = data.get("strategy", "mobile")

                if strategy not in ("mobile", "desktop"):
                    return failure("Invalid measurement strategy.", 400)

        else:

            keyword = data.get("keyword", "")

            if not isinstance(keyword, str) or len(keyword) > 150:
                return failure("Invalid target keyword.", 400)

            if action == "assist":

                evidence = engine.load_evidence(
                    data.get("token"),
                    current_user.id
                )

            else:

                country = data.get("country", "")

                if (
                    not keyword.strip()
                    or not isinstance(country, str)
                    or len(country) > 100
                ):
                    return failure("Enter valid research parameters.", 400)

        allowed, message = consume_usage(
            "monthly_ai_requests" if ai else "daily_analyses",
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":
                return failure(message, 429)

            if message == "Resource unavailable on your plan.":
                return failure(message, 403)

            return failure("Usage verification unavailable.", 503)

        if action == "scan":

            result = engine.scan(url)

            token = engine.sign_evidence(
                result,
                current_user.id
            )

            return jsonify({
                "success": True,
                "report": result,
                "token": token
            })

        if action == "performance":

            result = engine.pagespeed(url, strategy)

        elif action == "assist":

            result = engine.ai_assist(evidence, keyword)

        else:

            result = engine.live_keyword_research(keyword, country)

        return jsonify({
            "success": True,
            "result": result
        })

    except ValueError as exc:

        return failure(str(exc), 400)

    except engine.Unavailable as exc:

        return failure(str(exc), 503)

    except Exception:

        current_app.logger.exception("SEO command request failed.")

        return failure("Unable to complete SEO request.", 500)


@research_bp.after_request
def protect_seo_command(response):

    from flask import request

    if (
        request.path == "/seo-intelligence"
        or request.path.startswith("/api/seo-command/")
    ):

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

    return response

