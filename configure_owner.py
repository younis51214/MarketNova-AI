# MARKETNOVA AI - LOCAL OWNER CONFIGURATION

import json

from pathlib import Path

from app import app
from models import User


with app.app_context():

    if app.config.get("APP_ENV") != "development":

        raise SystemExit(
            "Owner setup is restricted to development."
        )

    email = input(
        "Enter your registered owner email: "
    ).strip().lower()

    user = User.query.filter_by(
        email=email
    ).first()

    if (
        user is None
        or not user.is_active
        or not user.email_verified
    ):

        raise SystemExit(
            "Verified active account not found."
        )

    path = (
        Path(app.instance_path)
        / "owner_access.json"
    )

    if path.exists():

        raise SystemExit(
            "Owner configuration already exists. "
            "No changes made."
        )

    print("Selected account:", user.email)

    confirmation = input(
        "Type CONFIRM to authorize this account: "
    )

    if confirmation != "CONFIRM":

        raise SystemExit("Setup cancelled.")

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    data = {
        "enabled": True,
        "user_id": user.id,
        "email": user.email
    }

    with path.open("x", encoding="utf-8") as file:

        json.dump(data, file, indent=4)

    print("[PASS] Owner account authorized.")
    print("[PASS] Private configuration created.")
    print("[PASS] Customer accounts unchanged.")