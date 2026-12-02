from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from tests.security_environment import (
    SecurityTestCase,
    TEMP_DIRECTORY,
    app,
    db
)

from dataset_models import Dataset

from services.dataset_service import (
    get_dataset_path,
    DatasetError
)


class DatasetSecurityTests(SecurityTestCase):

    def setUp(self):

        super().setUp()

        self.original_instance = app.instance_path

        self.test_instance = (
            Path(TEMP_DIRECTORY.name)
            / "private_storage"
        )

        self.test_instance.mkdir(
            parents=True,
            exist_ok=True
        )

        app.instance_path = str(self.test_instance)

        self.addCleanup(
            setattr,
            app,
            "instance_path",
            self.original_instance
        )

        self.dataset_id = self.upload(
            self.client_a
        )


    def upload(
        self,
        client,
        filename="security_sample.csv",
        content=b"Date,Revenue\n2025-01-01,5000\n2025-01-02,6000\n"
    ):

        response = client.post(

            "/api/datasets/upload",

            data={
                "dataset": (
                    BytesIO(content),
                    filename
                ),

                "dataset_name": "Private Security Dataset"
            },

            headers=self.csrf_headers(client),

            content_type="multipart/form-data"
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_data(as_text=True)
        )

        return response.get_json()[
            "dataset"
        ]["public_id"]


    def test_owner_dataset_visible(self):

        response = self.client_a.get(
            "/api/datasets"
        )

        self.assertEqual(response.status_code, 200)

        records = response.get_json()["datasets"]

        self.assertIn(

            self.dataset_id,

            [item["public_id"] for item in records]
        )


    def test_other_user_dataset_hidden(self):

        response = self.client_b.get(
            "/api/datasets"
        )

        self.assertEqual(response.status_code, 200)

        records = response.get_json()["datasets"]

        self.assertNotIn(

            self.dataset_id,

            [item["public_id"] for item in records]
        )


    def test_cross_account_analysis_blocked(self):

        response = self.client_b.post(

            f"/api/datasets/{self.dataset_id}/analysis",

            headers=self.csrf_headers(
                self.client_b
            )
        )

        self.assertEqual(response.status_code, 404)


    def test_cross_account_cleaning_blocked(self):

        response = self.client_b.post(

            f"/api/datasets/{self.dataset_id}/clean",

            json={},

            headers=self.csrf_headers(
                self.client_b
            )
        )

        self.assertEqual(response.status_code, 404)


    def test_private_file_ownership(self):

        with app.app_context():

            with self.assertRaises(DatasetError):

                get_dataset_path(
                    self.user_b,
                    self.dataset_id
                )


    def test_owner_file_access(self):

        with app.app_context():

            path = get_dataset_path(

                self.user_a,

                self.dataset_id
            )

            self.assertTrue(path.is_file())

            self.assertTrue(

                path.is_relative_to(
                    self.test_instance.resolve()
                )
            )


    def test_private_file_not_public(self):

        with app.app_context():

            record = Dataset.query.filter_by(

                public_id=self.dataset_id

            ).first()

            filename = record.stored_filename

        response = self.guest.get(

            "/static/uploads/datasets/" + filename
        )

        self.assertEqual(response.status_code, 404)


    def test_invalid_extension_rejected(self):

        response = self.client_a.post(

            "/api/datasets/upload",

            data={
                "dataset": (
                    BytesIO(b"invalid content"),
                    "invalid.exe"
                )
            },

            headers=self.csrf_headers(
                self.client_a
            ),

            content_type="multipart/form-data"
        )

        self.assertEqual(response.status_code, 400)


    def test_duplicate_upload_rejected(self):

        response = self.client_a.post(

            "/api/datasets/upload",

            data={
                "dataset": (
                    BytesIO(
                        b"Date,Revenue\n2025-01-01,5000\n2025-01-02,6000\n"
                    ),
                    "duplicate.csv"
                )
            },

            headers=self.csrf_headers(
                self.client_a
            ),

            content_type="multipart/form-data"
        )

        self.assertEqual(response.status_code, 400)


    def test_upload_requires_csrf(self):

        response = self.client_a.post(

            "/api/datasets/upload",

            data={
                "dataset": (
                    BytesIO(b"Revenue\n5000\n"),
                    "csrf_test.csv"
                )
            },

            content_type="multipart/form-data"
        )

        self.assertEqual(response.status_code, 400)


    def test_private_response_headers(self):

        response = self.client_a.get(
            "/api/datasets"
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(

            "no-store",

            response.headers.get(
                "Cache-Control", ""
            )
        )


    def test_storage_path_traversal_blocked(self):

        with app.app_context():

            record = Dataset.query.filter_by(

                public_id=self.dataset_id

            ).first()

            record.stored_filename = "../../outside.csv"

            db.session.commit()

            with self.assertRaisesRegex(
                DatasetError,
                "Invalid dataset storage path"
            ):

                get_dataset_path(

                    self.user_a,

                    self.dataset_id
                )


    def test_failed_analysis_not_processed(self):

        with patch(
            "dataset_routes.load_dataset"
        ) as loader:

            response = self.client_b.post(

                f"/api/datasets/{self.dataset_id}/analysis",

                headers=self.csrf_headers(
                    self.client_b
                )
            )

            self.assertEqual(
                response.status_code, 404
            )

            loader.assert_not_called()