
# MARKETNOVA AI - PERMANENT SECURE OWNER ACCESS

import json
import os

from pathlib import Path
from flask import current_app, has_request_context
from flask_login import current_user


def _matches_owner(data):

    return (
        isinstance(data, dict)
        and data.get("enabled") is True
        and type(data.get("user_id")) is int
        and data["user_id"] == current_user.id
        and isinstance(data.get("email"), str)
        and data["email"] == current_user.email
    )


def is_owner_account():

    if not has_request_context():
        return False

    if not current_user.is_authenticated:
        return False

    if not current_user.is_active:
        return False

    if not current_user.email_verified:
        return False

    try:

        # Server-side production owner authorization.
        # Never read owner identity from client requests.

        configured_owner = os.getenv(
            "MARKETNOVA_OWNER_ACCESS"
        )

        if configured_owner is not None:

            return _matches_owner(
                json.loads(configured_owner)
            )

        # Preserve existing local development authorization.

        if current_app.config.get("APP_ENV") != "development":
            return False

        if os.getenv("VERCEL") == "1":
            return False

        path = (
            Path(current_app.instance_path)
            / "owner_access.json"
        )

        if not path.is_file():
            return False

        return _matches_owner(
            json.loads(path.read_text(encoding="utf-8"))
        )

    except Exception:

        current_app.logger.warning(
            "Owner authorization failed."
        )

        return False
