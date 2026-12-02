import uuid
import secrets

from tests.security_environment import (

    SecurityTestCase,

    app,

    db,

    User
)


class APISecurityTests(SecurityTestCase):

    def test_guest_history_access(self):

        response = self.guest.get(

            "/api/analysis-history"
        )

        self.assertIn(

            response.status_code,

            (401, 403)
        )


    def test_guest_dataset_access(self):

        response = self.guest.get(

            "/api/datasets"
        )

        self.assertIn(

            response.status_code,

            (401, 403)
        )


    def test_missing_csrf_token(self):

        record = str(uuid.uuid4())

        response = self.client_a.delete(

            "/api/analysis-history/" + record
        )

        self.assertEqual(

            response.status_code,

            400
        )


    def test_invalid_csrf_token(self):

        record = str(uuid.uuid4())

        response = self.client_a.delete(

            "/api/analysis-history/" + record,

            headers={

                "X-CSRFToken": "invalid-token"
            }
        )

        self.assertEqual(

            response.status_code,

            400
        )


    def test_unverified_account_rejected(self):

        client = self.authenticated_client(

            self.unverified
        )

        response = client.get(

            "/api/analysis-history"
        )

        self.assertIn(

            response.status_code,

            (401, 403)
        )


    def test_inactive_account_rejected(self):

        client = self.authenticated_client(

            self.inactive
        )

        response = client.get(

            "/api/analysis-history"
        )

        self.assertIn(

            response.status_code,

            (401, 403)
        )


    def test_forged_session_rejected(self):

        with self.client_a.session_transaction() as session:

            session["_user_id"] = (

                str(self.user_a)

                + ":"

                + "0" * 64
            )

        response = self.client_a.get(

            "/api/analysis-history"
        )

        self.assertIn(

            response.status_code,

            (401, 403)
        )


    def test_password_change_invalidates_session(self):

        with app.app_context():

            user = db.session.get(

                User,

                self.user_a
            )

            user.set_password(

                secrets.token_urlsafe(24)
            )

            db.session.commit()

        response = self.client_a.get(

            "/api/analysis-history"
        )

        self.assertIn(

            response.status_code,

            (401, 403)
        )


    def test_invalid_history_filters(self):

        response = self.client_a.get(

            "/api/analysis-history?page=invalid"
        )

        self.assertEqual(

            response.status_code,

            400
        )


    def test_unknown_query_parameter(self):

        response = self.client_a.get(

            "/api/analysis-history?user_id=2"
        )

        self.assertEqual(

            response.status_code,

            400
        )


    def test_sql_injection_filter_rejected(self):

        response = self.client_a.get(

            "/api/analysis-history",

            query_string={

                "feature": "' OR 1=1 --"
            }
        )

        self.assertEqual(

            response.status_code,

            400
        )


    def test_private_security_headers(self):

        response = self.client_a.get(

            "/api/analysis-history"
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(

            response.headers.get(
                "X-Content-Type-Options"
            ),

            "nosniff"
        )

        self.assertEqual(

            response.headers.get(
                "X-Frame-Options"
            ),

            "DENY"
        )


    def test_history_rate_limiting(self):

        statuses = []

        for _ in range(35):

            response = self.client_a.get(

                "/api/analysis-history"
            )

            statuses.append(
                response.status_code
            )

        self.assertEqual(
            statuses[0], 200
        )

        self.assertIn(
            429, statuses
        )