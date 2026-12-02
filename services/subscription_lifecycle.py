# MARKETNOVA AI
# SUBSCRIPTION LIFECYCLE RULES

from types import MappingProxyType

from owner_access import is_owner_account


PLAN_LEVELS = MappingProxyType({
    "free": 0,
    "starter": 1,
    "growth": 2,
    "scale": 3
})


class SubscriptionLifecycleError(Exception):
    pass


def validate_plan(plan):

    if not isinstance(plan, str):
        raise SubscriptionLifecycleError(
            "Invalid subscription plan."
        )

    plan = plan.strip().lower()

    if plan not in PLAN_LEVELS:
        raise SubscriptionLifecycleError(
            "Unsupported subscription plan."
        )

    return plan


def get_plan_change_type(current_plan, target_plan):

    current_plan = validate_plan(current_plan)
    target_plan = validate_plan(target_plan)

    current_level = PLAN_LEVELS[current_plan]
    target_level = PLAN_LEVELS[target_plan]

    if target_level > current_level:
        return "upgrade"

    if target_level < current_level:
        return "downgrade"

    return "same_plan"


def get_transition_policy(current_plan, target_plan):

    current_plan = validate_plan(current_plan)
    target_plan = validate_plan(target_plan)

    if is_owner_account():

        return {
            "allowed": False,
            "action": "owner_exempt",
            "payment_required": False,
            "message": (
                "Owner accounts do not require "
                "a paid subscription."
            )
        }

    action = get_plan_change_type(
        current_plan,
        target_plan
    )

    result = {
        "allowed": True,
        "action": action,
        "current_plan": current_plan,
        "target_plan": target_plan,
        "payment_required": False,
        "effective_at": None,
        "preserve_datasets": True,
        "message": ""
    }

    if action == "upgrade":

        result.update({
            "payment_required": True,
            "effective_at": "after_verified_payment",
            "message": (
                "Your upgraded plan will activate "
                "after successful payment verification."
            )
        })

    elif action == "downgrade":

        result.update({
            "effective_at": "billing_period_end",
            "message": (
                "Your current plan will remain active "
                "until the billing period ends."
            )
        })

    else:

        result.update({
            "allowed": False,
            "message": (
                "You are already using this plan."
            )
        })

    return result


def get_cancellation_policy(current_plan):

    current_plan = validate_plan(current_plan)

    if is_owner_account():

        return {
            "allowed": False,
            "message": (
                "Owner accounts do not require cancellation."
            )
        }

    if current_plan == "free":

        return {
            "allowed": False,
            "message": (
                "There is no paid subscription to cancel."
            )
        }

    return {
        "allowed": True,
        "action": "cancel",
        "target_plan": "free",
        "effective_at": "billing_period_end",
        "preserve_datasets": True,
        "message": (
            "Your paid access will remain available "
            "until the current billing period ends."
        )
    }


def get_renewal_policy(current_plan):

    current_plan = validate_plan(current_plan)

    if is_owner_account() or current_plan == "free":

        return {
            "allowed": False,
            "payment_required": False,
            "message": "Subscription renewal is not required."
        }

    return {
        "allowed": True,
        "action": "renew",
        "target_plan": current_plan,
        "payment_required": True,
        "effective_at": "after_verified_payment",
        "message": (
            "Subscription renewal requires "
            "successful payment verification."
        )
    }