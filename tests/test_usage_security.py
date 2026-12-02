from datetime import datetime

from flask_login import login_user

from tests.security_environment import (
    SecurityTestCase,
    app,
    db,
    User
)

from services.usage_service import (
    consume_usage,
    get_resource_usage,
    get_usage_period,
    check_usage_limit
)


class UsageSecurityTests(SecurityTestCase):

    def authenticate(self, user_id):

        user = db.session.get(
            User,
            user_id
        )

        self.assertTrue(login_user(user))


    def test_daily_limit_enforced(self):

        with app.test_request_context("/"):

            self.authenticate(self.user_a)

            information = get_resource_usage(
                "daily_analyses"
            )

            limit = information["limit"]

            self.assertIsInstance(limit, int)

            success, message = consume_usage(
                "daily_analyses",
                amount=limit
            )

            self.assertTrue(success, message)

            success, message = consume_usage(
                "daily_analyses",
                amount=1
            )

            self.assertFalse(success)

            self.assertEqual(
                message,
                "Usage limit exceeded."
            )


    def test_usage_isolated_between_accounts(self):

        with app.test_request_context("/"):

            self.authenticate(self.user_a)

            success, message = consume_usage(
                "daily_analyses",
                amount=3
            )

            self.assertTrue(success, message)

        with app.test_request_context("/"):

            self.authenticate(self.user_b)

            information = get_resource_usage(
                "daily_analyses"
            )

            self.assertEqual(
                information["used"], 0
            )


    def test_invalid_usage_amounts(self):

        with app.test_request_context("/"):

            self.authenticate(self.user_a)

            for amount in (
                -1, 0, True, 1.5, "5"
            ):

                success, _ = consume_usage(

                    "daily_analyses",

                    amount=amount
                )

                self.assertFalse(success)


    def test_invalid_resource_rejected(self):

        with app.test_request_context("/"):

            self.authenticate(self.user_a)

            success, _ = consume_usage(
                "unlimited_access"
            )

            self.assertFalse(success)


    def test_guest_usage_rejected(self):

        with app.test_request_context("/"):

            success, _ = consume_usage(
                "daily_analyses"
            )

            self.assertFalse(success)


    def test_free_ai_quota_blocked(self):

        with app.test_request_context("/"):

            self.authenticate(self.user_a)

            success, _ = consume_usage(
                "monthly_ai_requests"
            )

            self.assertFalse(success)


    def test_free_report_quota_blocked(self):

        with app.test_request_context("/"):

            self.authenticate(self.user_a)

            success, _ = consume_usage(
                "monthly_report_exports"
            )

            self.assertFalse(success)


    def test_daily_reset_period(self):

        period, start, end = get_usage_period(

            "daily_analyses",

            datetime(2026, 12, 31, 23, 59)
        )

        self.assertEqual(period, "daily")

        self.assertEqual(
            start,
            datetime(2026, 12, 31)
        )

        self.assertEqual(
            end,
            datetime(2027, 1, 1)
        )


    def test_monthly_reset_period(self):

        period, start, end = get_usage_period(

            "monthly_ai_requests",

            datetime(2026, 12, 31, 23, 59)
        )

        self.assertEqual(period, "monthly")

        self.assertEqual(
            start,
            datetime(2026, 12, 1)
        )

        self.assertEqual(
            end,
            datetime(2027, 1, 1)
        )


    def test_oversized_usage_rejected(self):

        with app.test_request_context("/"):

            self.authenticate(self.user_a)

            information = get_resource_usage(
                "daily_analyses"
            )

            amount = information["limit"] + 1

            self.assertFalse(

                check_usage_limit(
                    "daily_analyses",
                    amount
                )
            )

            success, _ = consume_usage(

                "daily_analyses",

                amount
            )

            self.assertFalse(success)