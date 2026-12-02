# MARKETNOVA AI - SECURE OWNER ACCESS

import json

from pathlib import Path
from flask import current_app, has_request_context
from flask_login import current_user


def is_owner_account():

    if not has_request_context():
        return False

    if current_app.config.get("APP_ENV") != "development":
        return False

    if not current_user.is_authenticated:
        return False

    if not current_user.is_active:
        return False

    if not current_user.email_verified:
        return False

    try:

        path = (
            Path(current_app.instance_path)
            / "owner_access.json"
        )

        if not path.is_file():
            return False

        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        return (
            data.get("enabled") is True
            and type(data.get("user_id")) is int
            and data["user_id"] == current_user.id
            and data.get("email") == current_user.email
        )

    except Exception:

        current_app.logger.exception(
            "Owner authorization failed."
        )

        return False