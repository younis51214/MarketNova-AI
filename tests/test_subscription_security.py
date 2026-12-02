from tests.security_environment import (

    SecurityTestCase,

    app,

    db,

    User
)


class SubscriptionSecurityTests(SecurityTestCase):

    def test_free_user_cannot_access_forecast(self):

        response = self.client_a.get(

            "/predictive-intelligence"
        )

        self.assertEqual(

            response.status_code,

            403
        )


    def test_free_user_cannot_generate_forecast(self):

        response = self.client_a.post(

            "/api/intelligence/forecast",

            json={

                "dataset_id": "test-dataset",

                "horizon": 30
            },

            headers=self.csrf_headers(
                self.client_a
            )
        )

        self.assertEqual(

            response.status_code,

            403
        )


    def test_free_user_cannot_access_simulator(self):

        response = self.client_a.get(

            "/business-simulator"
        )

        self.assertEqual(

            response.status_code,

            403
        )


    def test_free_user_cannot_access_automation(self):

        response = self.client_a.get(

            "/marketing-automation"
        )

        self.assertEqual(

            response.status_code,

            403
        )


    def test_free_user_can_access_history(self):

        response = self.client_a.get(

            "/api/analysis-history"
        )

        self.assertEqual(

            response.status_code,

            200
        )


    def test_user_plan_field_cannot_grant_access(self):

        with app.app_context():

            user = db.session.get(

                User,

                self.user_a
            )

            user.subscription_plan = "scale"

            db.session.commit()

        response = self.client_a.get(

            "/predictive-intelligence"
        )

        self.assertEqual(

            response.status_code,

            403
        )


    def test_test_payment_mode_disabled(self):

        self.assertFalse(

            app.config["PAYMENT_TEST_MODE"]
        )


    def test_free_user_cannot_generate_paid_report(self):

        response = self.client_a.post(

            "/api/final-tools/business-reports",

            json={

                "revenue": 25000,

                "marketing_spend": 5000,

                "impressions": 100000,

                "clicks": 4500,

                "conversions": 350,

                "customers": 300
            },

            headers=self.csrf_headers(
                self.client_a
            )
        )

        self.assertEqual(

            response.status_code,

            403
        )