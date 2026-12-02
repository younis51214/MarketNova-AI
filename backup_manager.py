import sqlite3
import hashlib
import json

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing


DATABASE = Path(
    "instance/marketnova.db"
).resolve()

BACKUP_DIRECTORY = Path(
    "instance/backups/database"
).resolve()


def calculate_checksum(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(65536),
            b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def create_backup():

    if not DATABASE.is_file():

        raise FileNotFoundError(
            "MarketNova database not found."
        )

    BACKUP_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    destination = BACKUP_DIRECTORY / (
        f"marketnova_{timestamp}.db"
    )

    temporary = destination.with_suffix(".tmp")

    print("=" * 65)
    print("MARKETNOVA AI")
    print("DATABASE BACKUP MANAGER")
    print("=" * 65)

    try:

        with closing(sqlite3.connect(
            DATABASE.as_uri() + "?mode=ro",
            uri=True,
            timeout=30
        )) as source:

            with closing(sqlite3.connect(
                temporary
            )) as target:

                source.backup(target)

                integrity = target.execute(
                    "PRAGMA integrity_check"
                ).fetchall()

                if integrity != [("ok",)]:

                    raise RuntimeError(
                        "Backup integrity verification failed."
                    )

        temporary.replace(destination)

        checksum = calculate_checksum(destination)

        metadata = {

            "application": "MarketNova AI",

            "backup_file": destination.name,

            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "size_bytes": destination.stat().st_size,

            "sha256": checksum,

            "integrity_verified": True

        }

        destination.with_suffix(".json").write_text(

            json.dumps(metadata, indent=4),

            encoding="utf-8"

        )

        print("[PASS] Database backup created")
        print("[PASS] Backup integrity verified")
        print("[PASS] SHA-256 checksum generated")

        print(f"Backup: {destination.name}")

        print(
            f"Size: "
            f"{destination.stat().st_size / 1024:.2f} KB"
        )

        print("[PASS] Original database unchanged")

    except Exception:

        temporary.unlink(missing_ok=True)

        raise


if __name__ == "__main__":
    create_backup()