from decimal import Decimal
from datetime import datetime
from types import SimpleNamespace
import secrets

from tests.security_environment import (
    SecurityTestCase,
    app
)

from payment_service import (
    calculate_payment_amount,
    validate_payment_request,
    process_test_payment,
    is_test_mode_enabled,
    check_existing_payment
)

from services.subscription_service import (
    activate_subscription,
    calculate_expiry_date,
    get_active_subscription,
    verify_subscription_payment
)


class PaymentSecurityTests(SecurityTestCase):

    def test_test_payment_disabled(self):

        with app.app_context():

            self.assertFalse(
                is_test_mode_enabled()
            )

            success, transaction, _ = process_test_payment(

                self.user_a,

                "scale",

                "monthly",

                secrets.token_hex(32)
            )

            self.assertFalse(success)

            self.assertIsNone(transaction)


    def test_subscription_activation_disabled(self):

        with app.app_context():

            success, subscription, _ = activate_subscription(

                self.user_a,

                "MN-" + "A" * 32
            )

            self.assertFalse(success)

            self.assertIsNone(subscription)


    def test_no_active_demo_subscription(self):

        with app.app_context():

            self.assertIsNone(

                get_active_subscription(
                    self.user_a
                )
            )


    def test_server_side_monthly_prices(self):

        prices = {

            "starter": Decimal("19.00"),

            "growth": Decimal("49.00"),

            "scale": Decimal("99.00")
        }

        for plan, expected in prices.items():

            result = calculate_payment_amount(

                plan,

                "monthly"
            )

            self.assertEqual(

                result["total_amount"],

                expected
            )


    def test_yearly_discount_calculation(self):

        result = calculate_payment_amount(

            "growth",

            "yearly"
        )

        self.assertEqual(

            result["original_amount"],

            Decimal("588.00")
        )

        self.assertEqual(

            result["discount_amount"],

            Decimal("117.60")
        )

        self.assertEqual(

            result["total_amount"],

            Decimal("470.40")
        )


    def test_invalid_plan_rejected(self):

        for plan in (

            "admin",

            "owner",

            "premium",

            "free",

            None
        ):

            valid, _ = validate_payment_request(

                plan,

                "monthly"
            )

            self.assertFalse(valid)


    def test_invalid_billing_rejected(self):

        for billing in (

            "daily",

            "lifetime",

            None
        ):

            valid, _ = validate_payment_request(

                "growth",

                billing
            )

            self.assertFalse(valid)


    def test_payment_amount_tampering(self):

        transaction = SimpleNamespace(

            plan_name="scale",

            billing_cycle="monthly",

            original_amount=Decimal("99.00"),

            discount_amount=Decimal("0.00"),

            total_amount=Decimal("0.01")
        )

        self.assertFalse(

            verify_subscription_payment(
                transaction
            )
        )


    def test_valid_payment_amount(self):

        transaction = SimpleNamespace(

            plan_name="scale",

            billing_cycle="monthly",

            original_amount=Decimal("99.00"),

            discount_amount=Decimal("0.00"),

            total_amount=Decimal("99.00")
        )

        self.assertTrue(

            verify_subscription_payment(
                transaction
            )
        )


    def test_cross_account_payment_reuse(self):

        transaction = SimpleNamespace(

            user_id=self.user_a,

            plan_name="growth",

            billing_cycle="monthly",

            is_successful=True
        )

        success, result, _ = check_existing_payment(

            transaction,

            self.user_b,

            "growth",

            "monthly"
        )

        self.assertFalse(success)

        self.assertIsNone(result)


    def test_month_end_expiry_calculation(self):

        expiry = calculate_expiry_date(

            datetime(2026, 1, 31),

            "monthly"
        )

        self.assertEqual(

            expiry,

            datetime(2026, 2, 28)
        )


    def test_leap_year_expiry_calculation(self):

        expiry = calculate_expiry_date(

            datetime(2028, 2, 29),

            "yearly"
        )

        self.assertEqual(

            expiry,

            datetime(2029, 2, 28)
        )