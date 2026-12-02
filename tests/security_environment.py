import os
import secrets
import tempfile
import unittest

from pathlib import Path


# ISOLATED TEST DATABASE

TEMP_DIRECTORY = tempfile.TemporaryDirectory(
    prefix="marketnova_security_"
)

TEST_DATABASE = (
    Path(TEMP_DIRECTORY.name) / "security_test.db"
).resolve()


os.environ["DATABASE_URL"] = (
    "sqlite:///" + TEST_DATABASE.as_posix()
)

os.environ["SECRET_KEY"] = secrets.token_hex(48)

os.environ["PAYMENT_TEST_MODE"] = "false"

os.environ["APP_ENV"] = "testing"

os.environ["FLASK_DEBUG"] = "false"


from config import Config


Config.SQLALCHEMY_DATABASE_URI = os.environ["DATABASE_URL"]

Config.SECRET_KEY = os.environ["SECRET_KEY"]

Config.PAYMENT_TEST_MODE = False

Config.APP_ENV = "testing"

Config.MAIL_SUPPRESS_SEND = True

Config.TESTING = True


from app import app

from extensions import db, limiter

from models import User

from analysis_history_models import AnalysisHistory

from flask_wtf.csrf import generate_csrf

from flask import session


app.config.update(

    TESTING=True,

    WTF_CSRF_ENABLED=True,

    MAIL_SUPPRESS_SEND=True
)


# DATABASE SAFETY VERIFICATION

def verify_database():

    with app.app_context():

        engine = db.engine

        if engine.url.get_backend_name() != "sqlite":

            raise RuntimeError(
                "Isolated SQLite database required."
            )

        actual = Path(
            engine.url.database
        ).resolve()

        if actual != TEST_DATABASE:

            raise RuntimeError(
                "Unsafe database detected. Audit stopped."
            )

        if actual.name != "security_test.db":

            raise RuntimeError(
                "Unexpected database filename."
            )


verify_database()


class SecurityTestCase(unittest.TestCase):

    def setUp(self):

        verify_database()

        limiter.reset()

        with app.app_context():

            db.drop_all()

            db.create_all()

            self.user_a = self.create_user(
                "account-a@example.test"
            )

            self.user_b = self.create_user(
                "account-b@example.test"
            )

            self.unverified = self.create_user(

                "unverified@example.test",

                verified=False
            )

            self.inactive = self.create_user(

                "inactive@example.test",

                active=False
            )

            db.session.commit()

        self.client_a = self.authenticated_client(
            self.user_a
        )

        self.client_b = self.authenticated_client(
            self.user_b
        )

        self.guest = app.test_client()

        # Confirm valid sessions before running tests.

        for client in (
            self.client_a,
            self.client_b
        ):

            response = client.get(
                "/api/analysis-history"
            )

            if response.status_code != 200:

                raise RuntimeError(

                    "Authentication preflight failed. "

                    f"HTTP {response.status_code}"
                )

        # Reset counters after preflight requests.

        limiter.reset()


    def create_user(
        self,
        email,
        verified=True,
        active=True
    ):

        user = User(

            first_name="Security",

            last_name="Test",

            email=email,

            role="user",

            subscription_plan="free",

            email_verified=verified,

            account_status=(
                "active" if active else "disabled"
            ),

            terms_accepted=True
        )

        user.set_password(
            secrets.token_urlsafe(24)
        )

        db.session.add(user)

        db.session.flush()

        return user.id


    # REPAIRED AUTHENTICATION ENVIRONMENT

    def authenticated_client(self, user_id):

        client = app.test_client()

        client.environ_base.update({

            "REMOTE_ADDR": "127.0.0.1",

            "HTTP_USER_AGENT":
                "MarketNova-Security-Audit/1.0"
        })

        with app.app_context():

            user = db.session.get(
                User,
                user_id
            )

            if user is None:

                raise RuntimeError(
                    "Test account not found."
                )

            identity = user.get_id()

        # Generate identifier using the same
        # environment as the actual test client.

        with app.test_request_context(

            "/",

            environ_base=dict(
                client.environ_base
            )

        ):

            identifier = (
                app.login_manager
                ._session_identifier_generator()
            )

        with client.session_transaction() as stored:

            stored.clear()

            stored["_user_id"] = identity

            stored["_fresh"] = True

            stored["_id"] = identifier

        return client


    # VALID CSRF TOKEN GENERATION

    def csrf_headers(self, client):

        with app.test_request_context(

            "/",

            environ_base=dict(
                client.environ_base
            )

        ):

            token = generate_csrf()

            raw_token = session["csrf_token"]

        with client.session_transaction() as stored:

            stored["csrf_token"] = raw_token

        return {

            "X-CSRFToken": token
        }


    def tearDown(self):

        with app.app_context():

            db.session.remove()

            db.engine.dispose()


# REMOVE TEMPORARY TEST DATABASE

def cleanup():

    verify_database()

    with app.app_context():

        db.session.remove()

        db.engine.dispose()

    TEMP_DIRECTORY.cleanup()