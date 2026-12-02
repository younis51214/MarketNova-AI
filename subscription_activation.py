from flask import current_app

from services.subscription_service import (
    activate_subscription
)

from payment_service import (
    is_test_mode_enabled
)


# ==============================================
# AUTOMATIC SUBSCRIPTION ACTIVATION
# ==============================================

def activate_after_payment(user_id, transaction):

    if not is_test_mode_enabled():

        return (
            False,
            None,
            "Demo subscription activation disabled."
        )

    if transaction is None:

        return (
            False,
            None,
            "Payment transaction unavailable."
        )

    if transaction.user_id != user_id:

        return (
            False,
            None,
            "Invalid transaction ownership."
        )

    if transaction.payment_status != "succeeded":

        return (
            False,
            None,
            "Successful payment required."
        )

    if transaction.payment_mode != "test":

        return (
            False,
            None,
            "Unsupported payment mode."
        )

    try:

        success, subscription, message = (
            activate_subscription(

                user_id=user_id,

                transaction_id=transaction.transaction_id

            )
        )

        if not success:

            current_app.logger.warning(
                "Demo subscription activation unsuccessful."
            )

        return success, subscription, message

    except Exception:

        current_app.logger.exception(
            "Automatic subscription activation failed."
        )

        return (
            False,
            None,
            "Subscription activation unavailable."
        )