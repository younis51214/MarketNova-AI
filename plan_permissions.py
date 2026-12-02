from decimal import Decimal
from types import MappingProxyType


# ==============================================
# PLAN HIERARCHY
# ==============================================

PLAN_LEVELS = MappingProxyType({

    "free": 0,

    "starter": 1,

    "growth": 2,

    "scale": 3

})


# ==============================================
# SUBSCRIPTION PRICING
# ==============================================

PLAN_PRICES = MappingProxyType({

    "free": Decimal("0.00"),

    "starter": Decimal("19.00"),

    "growth": Decimal("49.00"),

    "scale": Decimal("99.00")

})

YEARLY_DISCOUNT = Decimal("0.20")

SUPPORTED_CURRENCY = "USD"


# ==============================================
# FEATURE PERMISSIONS
# ==============================================

FEATURE_PERMISSIONS = MappingProxyType({

    # FREE PLAN

    "analytics": "free",

    "health-score": "free",

    "datasets": "free",

    "academy": "free",


    # STARTER PLAN

    "ai-assistant": "starter",

    "content": "starter",

    "seo": "starter",

    "customers": "starter",


    # GROWTH PLAN

    "predictions": "growth",

    "competitors": "growth",

    "revenue-leakage": "growth",

    "budget": "growth",

    "reports": "growth",

    "roadmap": "growth",


    # SCALE PLAN

    "simulator": "scale",

    "risk": "scale",

    "opportunities": "scale",

    "automation": "scale"

})


# ==============================================
# FEATURE DISPLAY NAMES
# ==============================================

FEATURE_NAMES = MappingProxyType({

    "analytics": "Smart Marketing Analytics",

    "health-score": "Business Health Score",

    "datasets": "Intelligent Dataset Analyzer",

    "academy": "MarketNova AI Academy",

    "ai-assistant": "AI Marketing Advisor",

    "content": "AI Content Studio",

    "seo": "SEO Intelligence",

    "customers": "Customer Intelligence",

    "predictions": "Predictive Intelligence",

    "competitors": "Competitor Intelligence",

    "revenue-leakage": "Revenue Leakage Detector",

    "budget": "Marketing Budget Optimizer",

    "reports": "Intelligent Business Reports",

    "roadmap": "Business Growth Roadmap",

    "simulator": "What-If Business Simulator",

    "risk": "Marketing Risk Detector",

    "opportunities": "Business Opportunity Finder",

    "automation": "Smart Marketing Automation"

})


# ==============================================
# PLAN USAGE LIMITS
# ==============================================

PLAN_LIMITS = MappingProxyType({

    "free": MappingProxyType({

"daily_analyses": 12,

        "monthly_ai_requests": 0,

       "dataset_files": 12,

        "max_file_size_mb": 5,

        "storage_mb": 25,

        "monthly_report_exports": 0,

        "export_level": "basic"

    }),

    "starter": MappingProxyType({

        "daily_analyses": 50,

        "monthly_ai_requests": 500,

        "dataset_files": 20,

        "max_file_size_mb": 10,

        "storage_mb": 100,

        "monthly_report_exports": 0,

        "export_level": "standard"

    }),

    "growth": MappingProxyType({

        "daily_analyses": 250,

        "monthly_ai_requests": 2500,

        "dataset_files": 35,

        "max_file_size_mb": 15,

        "storage_mb": 200,

        "monthly_report_exports": 100,

        "export_level": "advanced"

    }),

    "scale": MappingProxyType({

        "daily_analyses": 1000,

        "monthly_ai_requests": 10000,

        "dataset_files": 50,

        "max_file_size_mb": 15,

        "storage_mb": 250,

        "monthly_report_exports": 500,

        "export_level": "advanced"

    })

})


# ==============================================
# PLAN VALIDATION
# ==============================================

def is_valid_plan(plan):

    return (

        isinstance(plan, str)

        and plan in PLAN_LEVELS

    )


def normalize_plan(plan):

    if not isinstance(plan, str):

        return "free"

    plan = plan.strip().lower()

    if plan not in PLAN_LEVELS:

        return "free"

    return plan


# ==============================================
# FEATURE VALIDATION
# ==============================================

def is_valid_feature(feature):

    return (

        isinstance(feature, str)

        and feature in FEATURE_PERMISSIONS

    )


# ==============================================
# REQUIRED SUBSCRIPTION PLAN
# ==============================================

def get_required_plan(feature):

    if not is_valid_feature(feature):

        return None

    return FEATURE_PERMISSIONS[feature]


# ==============================================
# FEATURE ACCESS VERIFICATION
# ==============================================

def has_feature_access(plan, feature):

    if not is_valid_plan(plan):

        return False

    if not is_valid_feature(feature):

        return False

    required_plan = FEATURE_PERMISSIONS[feature]

    return (

        PLAN_LEVELS[plan]

        >= PLAN_LEVELS[required_plan]

    )


# ==============================================
# AVAILABLE FEATURES
# ==============================================

def get_available_features(plan):

    if not is_valid_plan(plan):

        return []

    return [

        feature

        for feature in FEATURE_PERMISSIONS

        if has_feature_access(plan, feature)

    ]


# ==============================================
# LOCKED FEATURES
# ==============================================

def get_locked_features(plan):

    if not is_valid_plan(plan):

        return list(FEATURE_PERMISSIONS)

    return [

        feature

        for feature in FEATURE_PERMISSIONS

        if not has_feature_access(plan, feature)

    ]


# ==============================================
# PLAN LIMITS
# ==============================================

def get_plan_limits(plan):

    plan = normalize_plan(plan)

    return dict(PLAN_LIMITS[plan])


def get_usage_limit(plan, resource):

    if not is_valid_plan(plan):

        return None

    if not isinstance(resource, str):

        return None

    return PLAN_LIMITS[plan].get(resource)


# ==============================================
# SUBSCRIPTION PRICE
# ==============================================

def get_plan_price(plan, billing="monthly"):

    if not is_valid_plan(plan):

        raise ValueError("Invalid subscription plan.")

    if billing not in ("monthly", "yearly"):

        raise ValueError("Invalid billing cycle.")

    monthly_price = PLAN_PRICES[plan]

    if billing == "yearly":

        total = (

            monthly_price

            * Decimal("12")

            * (Decimal("1") - YEARLY_DISCOUNT)

        )

    else:

        total = monthly_price

    return total.quantize(Decimal("0.01"))


# ==============================================
# FEATURE ACCESS DETAILS
# ==============================================

def get_feature_access_details(plan, feature):

    valid_plan = is_valid_plan(plan)

    valid_feature = is_valid_feature(feature)

    if not valid_plan or not valid_feature:

        return {

            "allowed": False,

            "feature": feature,

            "required_plan": None,

            "message": "Invalid plan or feature."

        }

    allowed = has_feature_access(plan, feature)

    required_plan = get_required_plan(feature)

    return {

        "allowed": allowed,

        "feature": feature,

        "feature_name": FEATURE_NAMES[feature],

        "current_plan": plan,

        "required_plan": required_plan,

        "upgrade_required": not allowed,

        "message": (

            "Feature access available."

            if allowed

            else f"{required_plan.title()} plan required."

        )

    }


# ==============================================
# COMPLETE PLAN INFORMATION
# ==============================================

def get_plan_information(plan):

    plan = normalize_plan(plan)

    available = get_available_features(plan)

    locked = get_locked_features(plan)

    return {

        "plan": plan,

        "plan_name": plan.title(),

        "plan_level": PLAN_LEVELS[plan],

        "monthly_price": str(
            get_plan_price(plan, "monthly")
        ),

        "yearly_price": str(
            get_plan_price(plan, "yearly")
        ),

        "currency": SUPPORTED_CURRENCY,

        "total_features": len(FEATURE_PERMISSIONS),

        "available_feature_count": len(available),

        "locked_feature_count": len(locked),

        "available_features": available,

        "locked_features": locked,

        "usage_limits": get_plan_limits(plan)

    }


# ==============================================
# CONFIGURATION INTEGRITY VALIDATION
# ==============================================

def validate_permission_configuration():

    expected_counts = {

        "free": 4,

        "starter": 8,

        "growth": 14,

        "scale": 18

    }

    if len(FEATURE_PERMISSIONS) != 18:

        raise RuntimeError(
            "Feature configuration count is invalid."
        )

    if set(FEATURE_PERMISSIONS) != set(FEATURE_NAMES):

        raise RuntimeError(
            "Feature names configuration mismatch."
        )

    if set(PLAN_LEVELS) != set(PLAN_LIMITS):

        raise RuntimeError(
            "Plan limits configuration mismatch."
        )

    if set(PLAN_LEVELS) != set(PLAN_PRICES):

        raise RuntimeError(
            "Plan pricing configuration mismatch."
        )

    for feature, required_plan in FEATURE_PERMISSIONS.items():

        if required_plan not in PLAN_LEVELS:

            raise RuntimeError(
                f"Invalid required plan: {feature}"
            )

    for plan, expected in expected_counts.items():

        actual = len(
            get_available_features(plan)
        )

        if actual != expected:

            raise RuntimeError(
                f"Invalid feature count for {plan}."
            )

    resources = set(PLAN_LIMITS["free"])

    for plan, limits in PLAN_LIMITS.items():

        if set(limits) != resources:

            raise RuntimeError(
                f"Invalid resource configuration: {plan}"
            )

        for resource, value in limits.items():

            if resource == "export_level":

                if value not in (
                    "basic",
                    "standard",
                    "advanced"
                ):

                    raise RuntimeError(
                        "Invalid export level."
                    )

            elif type(value) is not int or value < 0:

                raise RuntimeError(
                    f"Invalid usage limit: {resource}"
                )

    return True


# Validate configuration on import.

validate_permission_configuration()