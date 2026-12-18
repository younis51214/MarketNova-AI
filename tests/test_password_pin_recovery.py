
import re
import pytest

from flask import Flask

from extensions import db, bcrypt
from models import User, PasswordReset
import password_pin_recovery as recovery


@pytest.fixture
def recovery_context(monkeypatch):
    app = Flask(__name__)

    app.config.update(
        TESTING=True,
        SECRET_KEY="isolated-recovery-unit-test-secret",
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        BCRYPT_LOG_ROUNDS=4
    )

    db.init_app(app)
    bcrypt.init_app(app)

    messages = []

    def fake_send(email, subject, body, html=None):
        messages.append(body)
        return True

    monkeypatch.setattr(recovery, "_send", fake_send)

    with app.app_context():
        db.metadata.create_all(
            bind=db.engine,
            tables=[User.__table__, PasswordReset.__table__]
        )

        user = User(
            first_name="Test",
            last_name="Owner",
            email="owner@example.test",
            email_verified=True,
            account_status="active",
            role="admin"
        )

        user.set_password("OriginalPassword!123")
        db.session.add(user)
        db.session.commit()

        yield user.id, messages

        db.session.remove()


def test_verified_pin_and_single_use(recovery_context):
    user_id, messages = recovery_context

    email = "owner@example.test"
    challenge = "test-browser-challenge"

    old_identity = db.session.get(User, user_id).get_id()

    recovery.request_pin(email, challenge)

    pin = re.search(r"PIN: (\d{6})", messages[-1]).group(1)

    assert recovery.verify_pin(email, "other-browser", pin) is None

    grant = recovery.verify_pin(email, challenge, pin)
    assert grant
    assert recovery.verify_pin(email, challenge, pin) is None

    assert recovery.finish_reset(
        email, challenge, "wrong-grant",
        "NewPassword!12345", "NewPassword!12345"
    )[0] is None

    assert recovery.finish_reset(
        email, challenge, grant,
        "NewPassword!12345", "DifferentPassword!123"
    )[0] is None

    updated_id, _ = recovery.finish_reset(
        email, challenge, grant,
        "NewPassword!12345", "NewPassword!12345"
    )

    assert updated_id == user_id

    user = db.session.get(User, user_id)

    assert user.check_password("NewPassword!12345")
    assert user.role == "admin"
    assert user.get_id() != old_identity

    assert not recovery.valid_grant(email, challenge, grant)


def test_pin_attempt_limit(recovery_context):
    _, messages = recovery_context

    email = "owner@example.test"
    challenge = "test-browser"

    recovery.request_pin(email, challenge)

    pin = re.search(r"PIN: (\d{6})", messages[-1]).group(1)

    wrong = "000000" if pin != "000000" else "111111"

    for _ in range(5):
        assert recovery.verify_pin(email, challenge, wrong) is None

    assert recovery.verify_pin(email, challenge, pin) is None


def test_expired_pin(recovery_context):
    from datetime import timedelta

    _, messages = recovery_context

    email = "owner@example.test"
    challenge = "test-browser"

    recovery.request_pin(email, challenge)

    pin = re.search(r"PIN: (\d{6})", messages[-1]).group(1)

    PasswordReset.query.update({
        "expires_at": recovery.current_time() - timedelta(seconds=1)
    })

    db.session.commit()

    assert recovery.verify_pin(email, challenge, pin) is None
