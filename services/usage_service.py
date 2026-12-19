from owner_access import is_owner_account

from datetime import datetime, timezone, timedelta

from flask import current_app

from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.dialects.postgresql import insert as postgresql_insert

from extensions import db

from usage_models import UsageCounter

from access_control import (
    is_verified_account,
    get_effective_plan
)

from flask_login import current_user

from plan_permissions import get_usage_limit


# ==============================================
# SUPPORTED USAGE RESOURCES
# ==============================================

TRACKED_RESOURCES = {

    "daily_analyses": "daily",

    "monthly_ai_requests": "monthly",

    "monthly_report_exports": "monthly"

}


# ==============================================
# UTC TIME
# ==============================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


# ==============================================
# RESOURCE VALIDATION
# ==============================================

def is_valid_resource(resource):

    return (

        isinstance(resource, str)

        and resource in TRACKED_RESOURCES

    )


# ==============================================
# USAGE PERIOD CALCULATION
# ==============================================

def get_usage_period(resource, now=None):

    if not is_valid_resource(resource):

        raise ValueError(
            "Invalid usage resource."
        )

    if now is None:

        now = utc_now()

    if now.tzinfo is not None:

        now = now.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    period_type = TRACKED_RESOURCES[resource]

    if period_type == "daily":

        start = now.replace(

            hour=0,

            minute=0,

            second=0,

            microsecond=0

        )

        end = start + timedelta(days=1)

    else:

        start = now.replace(

            day=1,

            hour=0,

            minute=0,

            second=0,

            microsecond=0

        )

        if start.month == 12:

            end = start.replace(

                year=start.year + 1,

                month=1

            )

        else:

            end = start.replace(

                month=start.month + 1

            )

    return period_type, start, end


# ==============================================
# CURRENT USER USAGE COUNTER
# ==============================================

def get_current_usage(resource):

    if not is_verified_account():

        raise PermissionError(
            "Verified account required."
        )

    if not is_valid_resource(resource):

        raise ValueError(
            "Invalid usage resource."
        )

    period_type, start, end = get_usage_period(
        resource
    )

    counter = UsageCounter.query.filter_by(

        user_id=current_user.id,

        resource=resource,

        period_type=period_type,

        period_start=start

    ).first()

    if counter is None:

        return 0

    return counter.usage_count


# ==============================================
# RESOURCE USAGE INFORMATION
# ==============================================

def get_resource_usage(resource):

    if not is_verified_account():

        raise PermissionError(
            "Verified account required."
        )

    if not is_valid_resource(resource):

        raise ValueError(
            "Invalid usage resource."
        )

    plan = get_effective_plan()

    limit = get_usage_limit(
        plan,
        resource
    )

    if type(limit) is not int or limit < 0:

        raise RuntimeError(
            "Invalid usage configuration."
        )

    period_type, start, end = get_usage_period(
        resource
    )

    counter = UsageCounter.query.filter_by(

        user_id=current_user.id,

        resource=resource,

        period_type=period_type,

        period_start=start

    ).first()

    used = counter.usage_count if counter else 0

    unlimited = is_owner_account()

    remaining = (
        None if unlimited
        else max(0, limit - used)
    )

    percentage = (

        round((used / limit) * 100, 2)

        if limit > 0

        else 0

    )

    return {

        "resource": resource,

        "plan": plan,

        "period_type": period_type,

        "used": used,

        "limit": None if unlimited else limit,

        "unlimited": unlimited,

        "remaining": remaining,

        "percentage": percentage,

        "limit_reached": not unlimited and used >= limit,

        "available": unlimited or limit > 0,

        "period_start":
            start.isoformat() + "Z",

        "reset_at":
            end.isoformat() + "Z"

    }


# ==============================================
# CHECK AVAILABLE QUOTA
# ==============================================

def check_usage_limit(resource, amount=1):

    if not is_verified_account():

        return False

    if not is_valid_resource(resource):

        return False

    if type(amount) is not int or amount <= 0:

        return False

    try:

        information = get_resource_usage(
            resource
        )

        return (

            information["available"]

            and (
                information.get("unlimited", False)
                or information["remaining"] >= amount
            )

        )

    except Exception:

        current_app.logger.exception(
            "Usage limit verification failed."
        )

        return False


# ==============================================
# ATOMIC USAGE CONSUMPTION
# ==============================================

def consume_usage(resource, amount=1):

    if not is_verified_account():

        return False, "Verified account required."

    if not is_valid_resource(resource):

        return False, "Invalid usage resource."

    if type(amount) is not int or amount <= 0:

        return False, "Invalid usage amount."

    try:

        dialect = db.engine.dialect.name

        if dialect == "sqlite":
            insert = sqlite_insert
        elif dialect == "postgresql":
            insert = postgresql_insert
        else:
            return False, "Unsupported database engine."

        plan = get_effective_plan()

        limit = get_usage_limit(
            plan,
            resource
        )

        if type(limit) is not int or limit <= 0:

            return False, "Resource unavailable on your plan."

        unlimited = is_owner_account()

        if not unlimited and amount > limit:

            return False, "Usage limit exceeded."

        now = utc_now()

        period_type, start, end = get_usage_period(
            resource,
            now
        )

        table = UsageCounter.__table__

        statement = insert(table).values(

            user_id=current_user.id,

            resource=resource,

            period_type=period_type,

            period_start=start,

            period_end=end,

            usage_count=amount,

            created_at=now,

            updated_at=now

        )

        # Atomic insert or conditional update.
        # The database checks the limit before
        # increasing an existing counter.

        statement = statement.on_conflict_do_update(

            index_elements=[

                table.c.user_id,

                table.c.resource,

                table.c.period_type,

                table.c.period_start

            ],

            set_={

                "usage_count":
                    table.c.usage_count + amount,

                "updated_at": now

            },

            where=(

                True if unlimited else (
                    table.c.usage_count <= limit - amount
                )

            )

        )

        # Separate transaction prevents committing
        # unrelated pending ORM changes.

        # Verify the actual atomic write result instead of relying
        # on driver-specific INSERT/UPSERT rowcount behavior.

        statement = statement.returning(table.c.usage_count)

        with db.engine.begin() as connection:

            result = connection.execute(
                statement
            )

            updated = result.scalar_one_or_none()

        if updated is None:

            if unlimited:

                current_app.logger.warning(
                    "Owner usage update returned no row."
                )

                return False, "Unable to record usage."

            return False, "Usage limit exceeded."

        return True, "Usage recorded successfully."

    except Exception:

        current_app.logger.exception(
            "Atomic usage update failed."
        )

        return False, "Unable to record usage."


# ==============================================
# COMPLETE USER USAGE SUMMARY
# ==============================================

def get_usage_summary():

    if not is_verified_account():

        raise PermissionError(
            "Verified account required."
        )

    plan = get_effective_plan()

    resources = {}

    for resource in TRACKED_RESOURCES:

        resources[resource] = get_resource_usage(
            resource
        )

    return {

        "plan": plan,

        "plan_name": plan.title(),

        "resources": resources,

        "timezone": "UTC",

        "generated_at":
            utc_now().isoformat() + "Z"

    }


# ==============================================
# USAGE HISTORY
# ==============================================

def get_usage_history(resource=None, limit=30):

    if not is_verified_account():

        raise PermissionError(
            "Verified account required."
        )

    if type(limit) is not int:

        raise ValueError(
            "Invalid history limit."
        )

    limit = max(
        1,
        min(limit, 100)
    )

    query = UsageCounter.query.filter_by(

        user_id=current_user.id

    )

    if resource is not None:

        if not is_valid_resource(resource):

            raise ValueError(
                "Invalid usage resource."
            )

        query = query.filter_by(

            resource=resource

        )

    records = query.order_by(

        UsageCounter.period_start.desc(),

        UsageCounter.id.desc()

    ).limit(limit).all()

    return [

        record.to_dict()

        for record in records

    ]