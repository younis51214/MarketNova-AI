import io
import uuid

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

import pandas as pd

from tests.security_environment import (
    SecurityTestCase,
    verify_database,
    app,
    db,
    limiter,
    AnalysisHistory
)

from payment_models import PaymentTransaction
from subscription_models import DemoSubscription

from services.usage_service import get_resource_usage

from flask_login import login_user
from models import User

from pathlib import Path
import tempfile


class ForecastSecurityTests(SecurityTestCase):

    def setUp(self):

        super().setUp()

        verify_database()

        self.storage = tempfile.TemporaryDirectory(
            prefix="marketnova_forecast_test_"
        )

        self.addCleanup(self.storage.cleanup)

        self.directory = Path(
            self.storage.name
        ).resolve()

        storage_patch = patch(
            "services.dataset_service.get_upload_directory",
            return_value=self.directory
        )

        storage_patch.start()

        self.addCleanup(storage_patch.stop)

        # Enable demo-plan resolution only inside
        # this isolated test process.

        for target in (
            "access_control.is_test_mode_enabled",
            "payment_service.is_test_mode_enabled",
            "services.subscription_service.is_test_mode_enabled"
        ):

            mode_patch = patch(
                target,
                return_value=True
            )

            mode_patch.start()

            self.addCleanup(mode_patch.stop)

        self.create_subscription(self.user_a)
        self.create_subscription(self.user_b)

    def create_subscription(self, user_id):

        now = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        with app.app_context():

            payment = PaymentTransaction(

                user_id=user_id,

                plan_name="growth",

                billing_cycle="monthly",

                original_amount=Decimal("49.00"),

                discount_amount=Decimal("0.00"),

                total_amount=Decimal("49.00"),

                payment_status="succeeded",

                payment_mode="test",

                idempotency_key=uuid.uuid4().hex,

                completed_at=now
            )

            db.session.add(payment)
            db.session.flush()

            subscription = DemoSubscription(

                user_id=user_id,

                payment_id=payment.id,

                plan_name="growth",

                billing_cycle="monthly",

                amount=Decimal("49.00"),

                subscription_status="active",

                subscription_mode="test",

                start_date=now - timedelta(days=1),

                end_date=now + timedelta(days=29)
            )

            db.session.add(subscription)
            db.session.commit()

    def create_dataset(self, days=120):

        dataframe = pd.DataFrame({

            "Date": pd.date_range(
                "2025-01-01",
                periods=days,
                freq="D"
            ).strftime("%Y-%m-%d"),

            "Revenue": [
                2500 + index * 12
                for index in range(days)
            ]
        })

        content = dataframe.to_csv(
            index=False
        ).encode("utf-8")

        response = self.client_a.post(

            "/api/datasets/upload",

            data={

                "dataset": (
                    io.BytesIO(content),
                    "forecast_security.csv"
                ),

                "dataset_name":
                    "Forecast Security Dataset"
            },

            content_type="multipart/form-data",

            headers=self.csrf_headers(
                self.client_a
            )
        )

        self.assertEqual(

            response.status_code,

            201,

            response.get_data(as_text=True)
        )

        return response.get_json()["dataset"]["public_id"]

    def forecast(self, client, dataset_id, horizon=30):

        return client.post(

            "/api/intelligence/forecast",

            json={

                "dataset_id": dataset_id,

                "horizon": horizon
            },

            headers=self.csrf_headers(client)
        )

    def history_count(self):

        with app.app_context():

            return AnalysisHistory.query.filter_by(

                feature="predictions"

            ).count()

    def test_growth_plan_access(self):

        response = self.client_a.get(
            "/predictive-intelligence"
        )

        self.assertEqual(
            response.status_code,
            200
        )

    def test_all_forecast_horizons(self):

        dataset_id = self.create_dataset()

        for horizon in (7, 14, 30, 60, 90):

            with self.subTest(horizon=horizon):

                limiter.reset()

                response = self.forecast(

                    self.client_a,

                    dataset_id,

                    horizon
                )

                self.assertEqual(

                    response.status_code,

                    200,

                    response.get_data(as_text=True)
                )

                result = response.get_json()

                self.assertTrue(result["success"])

                self.assertEqual(

                    result["prediction"]["status"],

                    "completed"
                )

                self.assertEqual(

                    len(result["prediction"]["forecast"]),

                    horizon
                )

    def test_cross_account_forecast(self):

        dataset_id = self.create_dataset()

        before = self.history_count()

        response = self.forecast(

            self.client_b,

            dataset_id
        )

        self.assertEqual(
            response.status_code,
            404
        )

        self.assertEqual(
            self.history_count(),
            before
        )

    def test_cross_account_column_inspection(self):

        dataset_id = self.create_dataset()

        response = self.client_b.post(

            "/api/intelligence/forecast-columns",

            json={
                "dataset_id": dataset_id
            },

            headers=self.csrf_headers(
                self.client_b
            )
        )

        self.assertEqual(
            response.status_code,
            404
        )

    def test_automatic_history_persistence(self):

        dataset_id = self.create_dataset()

        response = self.forecast(

            self.client_a,

            dataset_id
        )

        self.assertEqual(
            response.status_code,
            200
        )

        result = response.get_json()

        self.assertTrue(
            result["history"]["saved"]
        )

        public_id = result["history"]["public_id"]

        with app.app_context():

            record = AnalysisHistory.query.filter_by(

                public_id=public_id

            ).one()

            self.assertEqual(
                record.user_id,
                self.user_a
            )

            self.assertEqual(
                record.dataset_id,
                dataset_id
            )

            self.assertEqual(
                record.feature,
                "predictions"
            )

        owner_response = self.client_a.get(

            "/api/analysis-history/" + public_id
        )

        self.assertEqual(
            owner_response.status_code,
            200
        )

        other_response = self.client_b.get(

            "/api/analysis-history/" + public_id
        )

        self.assertEqual(
            other_response.status_code,
            404
        )

    def test_invalid_horizon_not_saved(self):

        dataset_id = self.create_dataset()

        before = self.history_count()

        response = self.forecast(

            self.client_a,

            dataset_id,

            365
        )

        self.assertEqual(
            response.status_code,
            400
        )

        self.assertEqual(
            self.history_count(),
            before
        )

    def test_insufficient_history_not_saved(self):

        dataset_id = self.create_dataset(days=10)

        before = self.history_count()

        response = self.forecast(

            self.client_a,

            dataset_id
        )

        self.assertEqual(
            response.status_code,
            422
        )

        self.assertEqual(
            self.history_count(),
            before
        )

    def test_missing_csrf_rejected(self):

        response = self.client_a.post(

            "/api/intelligence/forecast",

            json={

                "dataset_id": "invalid",

                "horizon": 30
            }
        )

        self.assertEqual(
            response.status_code,
            400
        )

    def usage_count(self):

        with app.test_request_context("/"):

            user = db.session.get(
                User,
                self.user_a
            )

            self.assertTrue(login_user(user))

            result = get_resource_usage(
                "daily_analyses"
            )

            return result["used"]

    def test_successful_forecast_consumes_usage(self):

        dataset_id = self.create_dataset()

        before = self.usage_count()

        response = self.forecast(

            self.client_a,

            dataset_id
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(

            self.usage_count(),

            before + 1
        )

    def test_invalid_forecast_does_not_consume_usage(self):

        dataset_id = self.create_dataset()

        before = self.usage_count()

        response = self.forecast(

            self.client_a,

            dataset_id,

            999
        )

        self.assertEqual(
            response.status_code,
            400
        )

        self.assertEqual(
            self.usage_count(),
            before
        )