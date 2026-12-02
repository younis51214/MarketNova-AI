from datetime import datetime, timedelta, timezone

from tests.test_forecast_security import (
    ForecastSecurityTests
)

from tests.security_environment import (
    app,
    db
)

from subscription_models import DemoSubscription

from unittest.mock import patch


class SubscriptionExpiryTests(
    ForecastSecurityTests
):

    def change_subscription(self, **values):

        with app.app_context():

            subscription = DemoSubscription.query.filter_by(

                user_id=self.user_a

            ).one()

            for key, value in values.items():

                setattr(
                    subscription,
                    key,
                    value
                )

            db.session.commit()

    def test_active_subscription_allowed(self):

        response = self.client_a.get(
            "/predictive-intelligence"
        )

        self.assertEqual(
            response.status_code,
            200
        )

    def test_expired_subscription_denied(self):

        now = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        self.change_subscription(

            start_date=now - timedelta(days=32),

            end_date=now - timedelta(days=1)
        )

        response = self.client_a.get(
            "/predictive-intelligence"
        )

        self.assertEqual(
            response.status_code,
            403
        )

    def test_cancelled_subscription_denied(self):

        self.change_subscription(

            subscription_status="cancelled"
        )

        response = self.client_a.get(
            "/predictive-intelligence"
        )

        self.assertEqual(
            response.status_code,
            403
        )

    def test_future_subscription_denied(self):

        now = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        self.change_subscription(

            start_date=now + timedelta(days=1),

            end_date=now + timedelta(days=31)
        )

        response = self.client_a.get(
            "/predictive-intelligence"
        )

        self.assertEqual(
            response.status_code,
            403
        )

    def test_starter_cannot_access_growth_feature(self):

        self.change_subscription(

            plan_name="starter"
        )

        response = self.client_a.get(
            "/predictive-intelligence"
        )

        self.assertEqual(
            response.status_code,
            403
        )

    def test_demo_subscription_disabled_in_production(self):

        with patch(

            "access_control.is_test_mode_enabled",

            return_value=False
        ):

            response = self.client_a.get(
                "/predictive-intelligence"
            )

            self.assertEqual(
                response.status_code,
                403
            )