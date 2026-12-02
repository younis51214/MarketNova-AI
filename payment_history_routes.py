from decimal import Decimal

from flask import (
    Blueprint,
    render_template,
    request,
    abort
)

from flask_login import (
    current_user,
    login_required
)

from extensions import limiter

from payment_models import PaymentTransaction


payment_history_bp = Blueprint(
    "payment_history",
    __name__
)


# ==============================================
# PRIVATE PAYMENT HISTORY
# ==============================================

@payment_history_bp.get("/payment-history")
@login_required
@limiter.limit("30 per minute")
def history():

    # ACCOUNT SECURITY

    if (
        not current_user.is_active
        or not current_user.email_verified
    ):

        abort(403)

    # VALIDATE SEARCH AND FILTER

    search = request.args.get(
        "search", ""
    ).strip()[:100]

    status = request.args.get(
        "status", "all"
    )

    allowed_statuses = (
        "all",
        "succeeded",
        "failed",
        "pending",
        "cancelled"
    )

    if status not in allowed_statuses:

        abort(400)

    page = request.args.get(
        "page",
        1,
        type=int
    )

    if page < 1 or page > 10000:

        abort(400)

    # STRICT ACCOUNT OWNERSHIP

    base_query = PaymentTransaction.query.filter_by(

        user_id=current_user.id,

        payment_mode="test"

    )

    # CALCULATE PAYMENT STATISTICS

    total_transactions = base_query.count()

    successful_payments = base_query.filter_by(
        payment_status="succeeded"
    ).count()

    failed_payments = base_query.filter_by(
        payment_status="failed"
    ).count()

    from sqlalchemy import func

    total_amount = base_query.filter_by(

        payment_status="succeeded",

        currency="USD"

    ).with_entities(

        func.sum(
            PaymentTransaction.total_amount
        )

    ).scalar() or Decimal("0.00")

    # FILTER TRANSACTIONS

    query = base_query

    if status != "all":

        query = query.filter_by(
            payment_status=status
        )

    if search:

        from sqlalchemy import or_

        query = query.filter(

            or_(

                PaymentTransaction.transaction_id.contains(
                    search,
                    autoescape=True
                ),

                PaymentTransaction.plan_name.contains(
                    search.lower(),
                    autoescape=True
                )

            )

        )

    # SECURE PAGINATION

    pagination = query.order_by(

        PaymentTransaction.created_at.desc(),

        PaymentTransaction.id.desc()

    ).paginate(

        page=page,

        per_page=15,

        error_out=False

    )

    # PREPARE DASHBOARD DATA

    statistics = {

        "total_transactions": total_transactions,

        "successful_payments": successful_payments,

        "failed_payments": failed_payments,

        "total_amount": format(
            total_amount,
            ".2f"
        )

    }

    return render_template(

        "payment_history.html",

        transactions=pagination.items,

        pagination=pagination,

        statistics=statistics,

        search=search,

        status=status

    )


# ==============================================
# SECURITY RESPONSE HEADERS
# ==============================================

@payment_history_bp.after_request
def secure_history_response(response):

    response.headers["Cache-Control"] = (
        "no-store, no-cache, "
        "must-revalidate, private"
    )

    response.headers["Pragma"] = "no-cache"

    response.headers["Expires"] = "0"

    response.headers[
        "X-Content-Type-Options"
    ] = "nosniff"

    response.headers[
        "X-Frame-Options"
    ] = "DENY"

    response.headers[
        "Referrer-Policy"
    ] = "no-referrer"

    response.headers[
        "X-Robots-Tag"
    ] = "noindex, nofollow"

    return response