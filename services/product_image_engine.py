import base64
import io
import re
from pathlib import Path

import requests
from dotenv import dotenv_values
from PIL import Image


class ProductImageEngine:

    @staticmethod
    def get_configuration():

        path = Path(__file__).resolve().parents[1] / ".env"
        # MARKETNOVA_CLOUD_ENV_V1
        import os as cloud_os
        config = {**dotenv_values(path), **cloud_os.environ}

        account = config.get("CLOUDFLARE_ACCOUNT_ID", "")
        token = config.get("CLOUDFLARE_API_TOKEN", "")
        model = config.get("CLOUDFLARE_IMAGE_MODEL", "")

        if not re.fullmatch(r"[a-fA-F0-9]{32}", account):
            raise RuntimeError("Image service configuration invalid.")

        if not token or len(token) < 30:
            raise RuntimeError("Image service unavailable.")

        if model != "@cf/black-forest-labs/flux-1-schnell":
            raise RuntimeError("Image model configuration invalid.")

        return account, token, model

    @staticmethod
    def validate_input(payload):

        if not isinstance(payload, dict):
            raise ValueError("Invalid request.")

        prompt = payload.get("prompt")

        if not isinstance(prompt, str):
            raise ValueError("Enter a product description.")

        prompt = prompt.strip()

        if not 10 <= len(prompt) <= 1500:
            raise ValueError("Prompt must contain 10 to 1500 characters.")

        return prompt

    @classmethod
    def generate(cls, prompt):

        account, token, model = cls.get_configuration()

        url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{account}/ai/run/{model}"
        )

        reserve_image_request()

        with requests.post(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": prompt,
                "steps": 4
            },
            timeout=(10, 150),
            stream=True,
            allow_redirects=False
        ) as response:

            response.raise_for_status()

            raw = bytearray()

            for chunk in response.iter_content(65536):
                raw.extend(chunk)

                if len(raw) > 16 * 1024 * 1024:
                    raise ValueError("Image response too large.")

            content_type = response.headers.get("Content-Type", "")

            if content_type.startswith("image/"):
                image_bytes = bytes(raw)
            else:
                import json

                data = json.loads(raw)

                if not data.get("success"):
                    raise RuntimeError("Image generation failed.")

                image_bytes = base64.b64decode(
                    data["result"]["image"],
                    validate=True
                )

        with Image.open(io.BytesIO(image_bytes)) as image:

            width, height = image.size

            if not (
                1 <= width <= 4096 and
                1 <= height <= 4096
            ):
                raise ValueError("Invalid image dimensions.")

            image.load()

            output = io.BytesIO()
            image.convert("RGB").save(output, format="PNG")

        return output.getvalue()


# MARKETNOVA_DAILY_IMAGE_QUOTA_V1

import sqlite3
from datetime import datetime, timezone

DAILY_IMAGE_LIMIT = 30


def reserve_image_request():
    # MARKETNOVA_POSTGRESQL_QUOTA_V1
    from flask import has_app_context

    if has_app_context():
        from extensions import db
        from sqlalchemy import text

        if db.engine.dialect.name == "postgresql":

            today = datetime.now(timezone.utc).date()

            with db.engine.begin() as conn:

                result = conn.execute(
                    text("""
                        INSERT INTO daily_image_usage (day, requests)
                        VALUES (:day, 1)
                        ON CONFLICT (day) DO UPDATE
                        SET requests = daily_image_usage.requests + 1
                        WHERE daily_image_usage.requests < :maximum
                        RETURNING requests
                    """),
                    {
                        "day": today,
                        "maximum": DAILY_IMAGE_LIMIT
                    }
                ).scalar_one_or_none()

                if result is None:
                    raise ImageQuotaExceeded(
                        "Daily image generation limit reached."
                    )

            return


    directory = Path(__file__).resolve().parents[1] / "instance"
    directory.mkdir(parents=True, exist_ok=True)

    database = directory / "image_quota.sqlite3"
    today = datetime.now(timezone.utc).date().isoformat()

    connection = sqlite3.connect(database, timeout=15)

    try:
        connection.execute("BEGIN IMMEDIATE")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS daily_image_usage (
                day TEXT PRIMARY KEY,
                requests INTEGER NOT NULL
            )
        """)

        row = connection.execute(
            "SELECT requests FROM daily_image_usage WHERE day = ?",
            (today,)
        ).fetchone()

        used = row[0] if row else 0

        if used >= DAILY_IMAGE_LIMIT:
            connection.rollback()
            raise ImageQuotaExceeded(
                "Daily image generation limit reached."
            )

        connection.execute("""
            INSERT INTO daily_image_usage (day, requests)
            VALUES (?, 1)
            ON CONFLICT(day) DO UPDATE
            SET requests = requests + 1
        """, (today,))

        connection.commit()

    finally:
        connection.close()


class ImageQuotaExceeded(RuntimeError):
    pass
