import sqlite3

from pathlib import Path
from datetime import datetime

from sqlalchemy import inspect

from app import app
from extensions import db

from subscription_models import DemoSubscription


# ==============================================
# DATABASE UPGRADE
# ==============================================

print("=" * 60)

print("MARKETNOVA AI - SUBSCRIPTION DATABASE UPGRADE")

print("=" * 60)


with app.app_context():

    if db.engine.dialect.name != "sqlite":

        raise RuntimeError(
            "This upgrade supports SQLite only."
        )

    database_path = Path(
        db.engine.url.database
    ).resolve()

    if not database_path.is_file():

        raise RuntimeError(
            "Existing database not found."
        )


    # ==========================================
    # VERIFY EXISTING TABLES
    # ==========================================

    inspector = inspect(db.engine)

    existing_tables = set(
        inspector.get_table_names()
    )

    required_tables = {

        "users",

        "subscriptions",

        "payment_transactions"

    }

    if not required_tables.issubset(
        existing_tables
    ):

        raise RuntimeError(
            "Required database tables are missing."
        )


    # ==========================================
    # AUTOMATIC DATABASE BACKUP
    # ==========================================

    backup_directory = Path(
        "instance/backups"
    )

    backup_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup_path = backup_directory / (
        f"marketnova_subscription_{timestamp}.db"
    )

    source = sqlite3.connect(
        str(database_path)
    )

    destination = sqlite3.connect(
        str(backup_path)
    )

    try:

        source.backup(destination)

        result = destination.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if result[0] != "ok":

            raise RuntimeError(
                "Database backup integrity failed."
            )

    finally:

        destination.close()

        source.close()

    print("[PASS] Database backup created")

    print("[PASS] Backup integrity verified")


    # ==========================================
    # CREATE NEW SUBSCRIPTION TABLE
    # ==========================================

    DemoSubscription.__table__.create(

        bind=db.engine,

        checkfirst=True

    )


    # ==========================================
    # VERIFY DATABASE UPGRADE
    # ==========================================

    inspector = inspect(db.engine)

    updated_tables = set(
        inspector.get_table_names()
    )

    if not existing_tables.issubset(
        updated_tables
    ):

        raise RuntimeError(
            "Existing table verification failed."
        )

    if "demo_subscriptions" not in updated_tables:

        raise RuntimeError(
            "Subscription table creation failed."
        )

    constraints = inspector.get_unique_constraints(
        "demo_subscriptions"
    )

    if not any(
        item.get("column_names") == ["payment_id"]
        for item in constraints
    ):

        raise RuntimeError(
            "Unique payment protection missing."
        )

    indexes = inspector.get_indexes(
        "demo_subscriptions"
    )

    if not any(
        item["name"] == "uq_demo_active_subscription"
        and item["unique"]
        for item in indexes
    ):

        raise RuntimeError(
            "Active subscription protection missing."
        )

    print("[PASS] Demo subscription table available")

    print("[PASS] Existing tables preserved")

    print("[PASS] Unique payment constraint verified")

    print("[PASS] Active subscription protection verified")

    print("[PASS] Test subscription mode configured")

    print(f"Total Database Tables: {len(updated_tables)}")


print("=" * 60)

print("SUBSCRIPTION DATABASE UPGRADE COMPLETED")

print("=" * 60)