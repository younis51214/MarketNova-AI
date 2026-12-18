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

from services.intelligence.content_studio_engine import (
    ContentStudioEngine
)

from services.intelligence.marketing_risk_engine import (
    MarketingRiskEngine
)

from services.intelligence.opportunity_engine import (
    OpportunityEngine
)


strategy_bp = Blueprint("strategy", __name__)


TOOLS = {
    "content-studio": {
        "feature": "content",
        "title": "AI Content Studio",
        "engine": ContentStudioEngine,
        "resource": "monthly_ai_requests",
        "sample": {
            "business": "MarketNova AI",
            "product": "Marketing Analytics Platform",
            "audience": "Small business owners",
            "benefit": "Clear marketing performance insights",
            "content_type": "Social Media",
            "tone": "Professional"
        }
    },

    "marketing-risk": {
        "feature": "risk",
        "title": "Marketing Risk Detector",
        "engine": MarketingRiskEngine,
        "resource": "daily_analyses",
        "sample": {
            "previous_revenue": 25000,
            "current_revenue": 7000,
            "previous_spend": 5000,
            "current_spend": 8000,
            "previous_customers": 250,
            "current_customers": 100
        }
    },

    "business-opportunities": {
        "feature": "opportunities",
        "title": "Business Opportunity Finder",
        "engine": OpportunityEngine,
        "resource": "daily_analyses",
        "sample": {
            "visitors": 10000,
            "orders": 400,
            "revenue": 20000,
            "marketing_spend": 5000,
            "target_conversion_rate": 6,
            "target_roas": 5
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

    if name == "marketing-risk":
        return render_template(
            "modules/market_threat_radar.html"
        )

    if name == "business-opportunities":
        return render_template(
            "modules/opportunity_discovery_lab.html"
        )

    return render_template(
        "modules/strategy_intelligence.html",
        tool_name=name,
        tool_title=tool["title"],
        schema=getattr(tool["engine"], "SCHEMA", {}),
        sample=tool["sample"],
        content_types=ContentStudioEngine.TYPES,
        tones=ContentStudioEngine.TONES
    )


@strategy_bp.get("/content-studio")
@login_required
@limiter.limit("30 per minute")
def content_studio():

    # MARKETNOVA_PRODUCT_STUDIO_V1
    from product_studio_routes import render_product_studio
    return render_product_studio()


@strategy_bp.get("/marketing-risk")
@login_required
@limiter.limit("30 per minute")
def marketing_risk():

    return render_tool("marketing-risk")


@strategy_bp.get("/business-opportunities")
@login_required
@limiter.limit("30 per minute")
def business_opportunities():

    return render_tool("business-opportunities")


@strategy_bp.post("/api/strategy/<tool_name>")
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
            "Strategy calculation failed."
        )

        return error("Analysis unavailable.", 500)

    try:

        allowed, message = consume_usage(
            tool["resource"],
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":
                return error("Usage allowance reached.", 429)

            if message == "Resource unavailable on your plan.":
                return error("Tool unavailable on your plan.", 403)

            return error("Usage verification unavailable.", 503)

        return jsonify(result)

    except Exception:

        current_app.logger.exception(
            "Strategy usage verification failed."
        )

        return error("Unable to complete request.", 503)


@strategy_bp.after_request
def protect_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response


# MARKETNOVA MARKET THREAT RADAR V2

@strategy_bp.post("/api/market-threat-radar/<action>")
@limiter.limit("15 per minute")
def market_threat_radar_api(action):

    from flask import jsonify, request, current_app

    from final_tools_routes import (
        check_access,
        reserve_usage
    )

    from services import market_threat_radar as radar

    def respond(payload, status=200):

        response = jsonify(payload)
        response.status_code = status

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "no-referrer"

        return response

    def failure(message, status):

        return respond({
            "success": False,
            "message": message
        }, status)

    denied = check_access("risk")

    if denied is not None:
        return denied

    if action not in ("scan", "simulate"):
        return failure("Unknown threat radar action.", 404)

    if not request.is_json:
        return failure("JSON request required.", 415)

    if request.content_length and request.content_length > 16000:
        return failure("Request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Invalid assessment request.", 400)

    try:

        if action == "simulate":

            return respond({
                "success": True,
                "simulation": radar.simulate(data)
            })

        config = radar.normalize(data)

        denied = reserve_usage("daily_analyses")

        if denied is not None:
            return denied

        live = False
        notice = ""

        if config["live"]:

            if check_access("ai-assistant") is not None:

                notice = (
                    "Live research requires AI feature access. "
                    "A local conditional assessment was prepared."
                )

            elif not radar.live_available():

                notice = (
                    "Live browser research is not configured. "
                    "The assessment uses reported information "
                    "and conditional exposure rules."
                )

            elif reserve_usage("monthly_ai_requests") is not None:

                notice = (
                    "Monthly AI allowance unavailable. "
                    "Local risk assessment was used."
                )

            else:

                live = True

        report = radar.assess(
            config,
            use_live=live,
            notice=notice
        )

        return respond({
            "success": True,
            "report": report
        })

    except ValueError as exc:

        return failure(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Market threat radar request failed."
        )

        return failure("Unable to complete risk assessment.", 500)



# MARKETNOVA OPPORTUNITY DISCOVERY LAB V2

@strategy_bp.post("/api/opportunity-discovery/<action>")
@limiter.limit("10 per minute")
def opportunity_discovery_api(action):

    from flask import jsonify, request, current_app

    from final_tools_routes import (
        check_access,
        reserve_usage
    )

    from services import opportunity_discovery_lab as discovery

    def respond(payload, status=200):

        response = jsonify(payload)

        response.status_code = status

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "no-referrer"

        return response

    def failure(message, status):

        return respond({
            "success": False,
            "message": message
        }, status)

    denied = check_access("opportunities")

    if denied is not None:
        return denied

    if action not in ("search", "validate"):
        return failure("Unknown discovery action.", 404)

    if not request.is_json:
        return failure("JSON request required.", 415)

    if request.content_length and request.content_length > 12000:
        return failure("Request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Invalid discovery request.", 400)

    try:

        if action == "validate":

            return respond({
                "success": True,
                "validation": discovery.validate_experiment(data)
            })

        config = discovery.normalize(data)

        denied = check_access("ai-assistant")

        if denied is not None:
            return denied

        if not discovery.available():

            return failure(
                "Live market research is not configured.",
                503
            )

        denied = reserve_usage("daily_analyses")

        if denied is not None:
            return denied

        denied = reserve_usage("monthly_ai_requests")

        if denied is not None:
            return denied

        return respond({
            "success": True,
            "report": discovery.report(config)
        })

    except ValueError as exc:

        return failure(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Opportunity discovery request failed."
        )

        return failure("Unable to complete opportunity discovery.", 500)
