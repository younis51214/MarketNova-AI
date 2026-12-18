# MARKETNOVA_PERSISTENT_STORAGE_V1

from extensions import db
from sqlalchemy import text
from pathlib import Path
import tempfile
import os
import re


def cloud_storage_enabled():
    return db.engine.dialect.name == "postgresql"


def validate_key(category, filename):
    if category not in ("datasets", "profile_pictures"):
        raise ValueError("Invalid storage category.")

    if not re.fullmatch(
        r"[a-f0-9]{32}\\.(csv|xlsx|json|jpg)",
        filename
    ):
        raise ValueError("Invalid storage filename.")


def save_private_file(category, filename, content, user_id):
    validate_key(category, filename)

    db.session.execute(
        text("""
            INSERT INTO private_file_storage
            (category, filename, user_id, content)
            VALUES (:category, :filename, :user_id, :content)
        """),
        {
            "category": category,
            "filename": filename,
            "user_id": user_id,
            "content": bytes(content)
        }
    )


def read_private_file(category, filename, user_id):
    validate_key(category, filename)

    content = db.session.execute(
        text("""
            SELECT content FROM private_file_storage
            WHERE category = :category
              AND filename = :filename
              AND user_id = :user_id
        """),
        {
            "category": category,
            "filename": filename,
            "user_id": user_id
        }
    ).scalar_one_or_none()

    return bytes(content) if content is not None else None


def delete_private_file(category, filename, user_id):
    validate_key(category, filename)

    db.session.execute(
        text("""
            DELETE FROM private_file_storage
            WHERE category = :category
              AND filename = :filename
              AND user_id = :user_id
        """),
        {
            "category": category,
            "filename": filename,
            "user_id": user_id
        }
    )


def materialize_private_file(category, filename, user_id, path):
    content = read_private_file(category, filename, user_id)

    if content is None:
        return False

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fd, temporary = tempfile.mkstemp(dir=path.parent)

    try:
        with os.fdopen(fd, "wb") as output:
            output.write(content)

        os.replace(temporary, path)

    finally:
        Path(temporary).unlink(missing_ok=True)

    return True
