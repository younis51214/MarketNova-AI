# ==============================================
# MARKETNOVA AI
# SUBSCRIPTION RENEWAL DATE ENGINE
# Intelligence Beyond Data
# ==============================================

import calendar

from datetime import datetime, timezone


class SubscriptionRenewalError(Exception):

    pass


def utc_now():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


# ==============================================
# NORMALIZE UTC DATETIME
# ==============================================

def normalize_datetime(value):

    if not isinstance(value, datetime):

        raise SubscriptionRenewalError(
            "Invalid subscription date."
        )

    if value.tzinfo is not None:

        return value.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    return value


# ==============================================
# CALENDAR-BASED BILLING PERIOD
# ==============================================

def add_billing_period(start_date, billing_cycle):

    start_date = normalize_datetime(
        start_date
    )

    if billing_cycle == "monthly":

        months = 1

    elif billing_cycle == "yearly":

        months = 12

    else:

        raise SubscriptionRenewalError(
            "Invalid billing cycle."
        )

    month_index = (
        start_date.month - 1 + months
    )

    year = (
        start_date.year + month_index // 12
    )

    month = (
        month_index % 12 + 1
    )

    last_day = calendar.monthrange(
        year,
        month
    )[1]

    day = min(
        start_date.day,
        last_day
    )

    return start_date.replace(

        year=year,

        month=month,

        day=day

    )


# ==============================================
# CALCULATE RENEWAL DURATION
# ==============================================

def calculate_renewal_period(

    current_end_date,

    billing_cycle,

    reference_time=None

):

    now = (

        utc_now()

        if reference_time is None

        else normalize_datetime(
            reference_time
        )

    )

    if current_end_date is not None:

        current_end_date = normalize_datetime(
            current_end_date
        )

    active_subscription = (

        current_end_date is not None

        and current_end_date > now

    )

    if active_subscription:

        renewal_start = current_end_date

    else:

        renewal_start = now

    renewal_end = add_billing_period(

        renewal_start,

        billing_cycle

    )

    remaining_seconds = (

        max(

            0,

            int(
                (
                    current_end_date - now
                ).total_seconds()
            )

        )

        if current_end_date is not None

        else 0

    )

    return {

        "renewal_type": (

            "extension"

            if active_subscription

            else "reactivation"

        ),

        "billing_cycle": billing_cycle,

        "renewal_start": renewal_start,

        "renewal_end": renewal_end,

        "preserved_seconds": remaining_seconds,

        "preserve_existing_access": (
            active_subscription
        ),

        "payment_required": True,

        "currency": "USD"

    }


# ==============================================
# SAFE RENEWAL PREVIEW
# ==============================================

def get_renewal_preview(

    current_end_date,

    billing_cycle,

    reference_time=None

):

    result = calculate_renewal_period(

        current_end_date,

        billing_cycle,

        reference_time

    )

    result["renewal_start"] = (

        result["renewal_start"].isoformat()
        + "Z"

    )

    result["renewal_end"] = (

        result["renewal_end"].isoformat()
        + "Z"

    )

    return result


# ==============================================
# END OF RENEWAL DATE ENGINE
# ==============================================