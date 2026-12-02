import json
import uuid

from tests.security_environment import (

    SecurityTestCase,

    app,

    db,

    AnalysisHistory
)


class AccountIsolationTests(SecurityTestCase):

    def create_report(self, user_id, title):

        public_id = str(uuid.uuid4())

        result = json.dumps({

            "success": True,

            "metrics": {

                "revenue": 25000,

                "marketing_spend": 5000
            }
        })

        with app.app_context():

            record = AnalysisHistory(

                public_id=public_id,

                user_id=user_id,

                feature="analytics",

                title=title,

                result_json=result,

                result_size=len(
                    result.encode("utf-8")
                ),

                engine_version="1.0.0"
            )

            db.session.add(record)

            db.session.commit()

        return public_id


    def test_owner_can_read_report(self):

        record = self.create_report(

            self.user_a,

            "Account A Private Report"
        )

        response = self.client_a.get(

            "/api/analysis-history/" + record
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertTrue(
            response.get_json()["success"]
        )


    def test_other_user_cannot_read_report(self):

        record = self.create_report(

            self.user_a,

            "Private Account A Report"
        )

        response = self.client_b.get(

            "/api/analysis-history/" + record
        )

        self.assertEqual(
            response.status_code, 404
        )

        self.assertNotIn(

            b"Private Account A Report",

            response.data
        )


    def test_history_listing_is_isolated(self):

        self.create_report(

            self.user_a,

            "Account A Report"
        )

        self.create_report(

            self.user_b,

            "Account B Report"
        )

        response = self.client_a.get(

            "/api/analysis-history"
        )

        self.assertEqual(
            response.status_code, 200
        )

        records = response.get_json()["records"]

        titles = [
            item["title"] for item in records
        ]

        self.assertIn(
            "Account A Report", titles
        )

        self.assertNotIn(
            "Account B Report", titles
        )


    def test_other_user_cannot_delete_report(self):

        record = self.create_report(

            self.user_a,

            "Protected Report"
        )

        response = self.client_b.delete(

            "/api/analysis-history/" + record,

            headers=self.csrf_headers(
                self.client_b
            )
        )

        self.assertEqual(
            response.status_code, 404
        )

        with app.app_context():

            existing = AnalysisHistory.query.filter_by(

                public_id=record

            ).first()

            self.assertIsNotNone(existing)


    def test_owner_can_delete_report(self):

        record = self.create_report(

            self.user_a,

            "Owner Report"
        )

        response = self.client_a.delete(

            "/api/analysis-history/" + record,

            headers=self.csrf_headers(
                self.client_a
            )
        )

        self.assertEqual(
            response.status_code, 200
        )

        with app.app_context():

            existing = AnalysisHistory.query.filter_by(

                public_id=record

            ).first()

            self.assertIsNone(existing)


    def test_guest_cannot_read_private_report(self):

        record = self.create_report(

            self.user_a,

            "Private Report"
        )

        response = self.guest.get(

            "/api/analysis-history/" + record
        )

        self.assertIn(

            response.status_code,

            (401, 403)
        )


    def test_private_cache_headers(self):

        response = self.client_a.get(

            "/api/analysis-history"
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertIn(

            "no-store",

            response.headers.get(
                "Cache-Control", ""
            )
        )

        self.assertIn(

            "private",

            response.headers.get(
                "Cache-Control", ""
            )
        )