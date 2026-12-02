# MARKETNOVA AI - CENTRAL INTELLIGENCE HUB

from flask import (
    Blueprint,
    render_template,
    abort,
    current_app
)

from flask_login import login_required

from extensions import limiter

from access_control import (
    is_verified_account,
    can_access_feature,
    get_effective_plan
)

from owner_access import is_owner_account


hub_bp = Blueprint("intelligence_hub", __name__)


TOOLS = (

    (
        "analytics",
        "Smart Marketing Analytics",
        "Performance Intelligence",
        "Analyze revenue, ROAS, conversion rates and marketing costs.",
        "Free",
        "/marketing-analytics",
        "01"
    ),

    (
        "ai-assistant",
        "AI Marketing Advisor",
        "Strategic Intelligence",
        "Generate rule-based marketing strategies and recommendations.",
        "Starter",
        "/marketing-advisor",
        "02"
    ),

    (
        "predictions",
        "Predictive Intelligence",
        "Predictive Analytics",
        "Forecast future revenue using historical business data.",
        "Growth",
        "/predictive-intelligence",
        "03"
    ),

    (
        "competitors",
        "Competitor Intelligence",
        "Market Research",
        "Compare competitor positioning and market performance.",
        "Growth",
        '/competitor-intelligence',
        "04"
    ),

    (
        "health-score",
        "Business Health Score",
        "Performance Intelligence",
        "Evaluate business performance using measurable indicators.",
        "Free",
        '/business-health',
        "05"
    ),

    (
        "revenue-leakage",
        "Revenue Leakage Detector",
        "Financial Intelligence",
        "Identify potential revenue losses and inefficient spending.",
        "Growth",
        '/revenue-leakage',
        "06"
    ),

    (
        "budget",
        "Marketing Budget Optimizer",
        "Financial Intelligence",
        "Evaluate marketing budget allocation opportunities.",
        "Growth",
        '/budget-optimizer',
        "07"
    ),

    (
        "datasets",
        "Intelligent Dataset Analyzer",
        "Data Intelligence",
        "Upload, clean, visualize and analyze business datasets.",
        "Free",
        "/dataset-analyzer",
        "08"
    ),

    (
        "content",
        "AI Content Studio",
        "Content Intelligence",
        "Develop marketing content and campaign ideas.",
        "Starter",
        '/content-studio',
        "09"
    ),

    (
        "customers",
        "Customer Intelligence",
        "Customer Analytics",
        "Understand customer behavior and acquisition performance.",
        "Starter",
        '/customer-intelligence',
        "10"
    ),

    (
        "seo",
        "SEO Intelligence",
        "Search Intelligence",
        "Evaluate search visibility and optimization opportunities.",
        "Starter",
        '/seo-intelligence',
        "11"
    ),

    (
        "simulator",
        "What-If Business Simulator",
        "Predictive Analytics",
        "Explore hypothetical business performance scenarios.",
        "Scale",
        '/business-simulator',
        "12"
    ),

    (
        "reports",
        "Intelligent Business Reports",
        "Reporting Intelligence",
        "Generate structured business performance reports.",
        "Growth",
        '/business-reports',
        "13"
    ),

    (
        "roadmap",
        "Business Growth Roadmap",
        "Strategic Intelligence",
        "Build structured business improvement plans.",
        "Growth",
        '/growth-roadmap',
        "14"
    ),

    (
        "risk",
        "Marketing Risk Detector",
        "Risk Intelligence",
        "Identify potential marketing performance risks.",
        "Scale",
        '/marketing-risk',
        "15"
    ),

    (
        "opportunities",
        "Business Opportunity Finder",
        "Strategic Intelligence",
        "Discover potential business growth opportunities.",
        "Scale",
        '/business-opportunities',
        "16"
    ),

    (
        "automation",
        "Smart Marketing Automation",
        "Automation Intelligence",
        "Configure repeatable marketing workflows.",
        "Scale",
        '/marketing-automation',
        "17"
    ),

    (
        "academy",
        "MarketNova AI Academy",
        "Learning Center",
        "Learn marketing analytics and business intelligence.",
        "Free",
        '/academy',
        "18"
    )

)


@hub_bp.get("/intelligence-tools")
@login_required
@limiter.limit("30 per minute")
def intelligence_tools():

    if not is_verified_account():
        abort(403)

    registered_routes = {

        rule.rule

        for rule in current_app.url_map.iter_rules()

        if "GET" in rule.methods

    }

    tools = []

    for (
        feature,
        name,
        category,
        description,
        required_plan,
        route,
        number
    ) in TOOLS:

        permitted = can_access_feature(feature)

        implemented = (
            route is not None
            and route in registered_routes
        )

        if not implemented:

            status = "coming-soon"

        elif permitted:

            status = "available"

        else:

            status = "locked"

        tools.append({

            "feature": feature,
            "name": name,
            "category": category,
            "description": description,
            "required_plan": required_plan,
            "number": number,
            "status": status,
            "url": route if status == "available" else None

        })

    summary = {

        "total": len(tools),

        "available": sum(
            t["status"] == "available"
            for t in tools
        ),

        "locked": sum(
            t["status"] == "locked"
            for t in tools
        ),

        "upcoming": sum(
            t["status"] == "coming-soon"
            for t in tools
        )

    }

    plan = (
        "Owner"
        if is_owner_account()
        else get_effective_plan().title()
    )

    return render_template(

        "modules/intelligence_hub.html",

        tools=tools,

        summary=summary,

        current_plan=plan

    )


@hub_bp.after_request
def protect_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response