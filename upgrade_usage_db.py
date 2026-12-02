import sqlite3

from pathlib import Path
from datetime import datetime

from sqlalchemy import inspect

from app import app
from extensions import db

from usage_models import UsageCounter


# ==============================================
# DATABASE UPGRADE
# ==============================================

print("=" * 65)

print("MARKETNOVA AI - USAGE DATABASE UPGRADE")

print("=" * 65)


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
    # VERIFY EXISTING DATABASE
    # ==========================================

    inspector = inspect(db.engine)

    existing_tables = set(
        inspector.get_table_names()
    )

    required_tables = {

        "users",

        "subscriptions",

        "payment_transactions",

        "demo_subscriptions"

    }

    if not required_tables.issubset(
        existing_tables
    ):

        raise RuntimeError(
            "Required database tables are missing."
        )

    print("[PASS] Existing database verified")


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

        f"marketnova_usage_{timestamp}.db"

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
    # CREATE USAGE TRACKING TABLE
    # ==========================================

    UsageCounter.__table__.create(

        bind=db.engine,

        checkfirst=True

    )

    inspector = inspect(db.engine)

    updated_tables = set(
        inspector.get_table_names()
    )

    if "usage_counters" not in updated_tables:

        raise RuntimeError(
            "Usage tracking table creation failed."
        )

    print("[PASS] Usage tracking table available")


    # ==========================================
    # VERIFY EXISTING TABLES
    # ==========================================

    if not existing_tables.issubset(
        updated_tables
    ):

        raise RuntimeError(
            "Existing database table verification failed."
        )

    print("[PASS] Existing database tables preserved")


    # ==========================================
    # VERIFY UNIQUE CONSTRAINT
    # ==========================================

    unique_constraints = (
        inspector.get_unique_constraints(
            "usage_counters"
        )
    )

    required_columns = {

        "user_id",

        "resource",

        "period_type",

        "period_start"

    }

    if not any(

        set(item.get("column_names", []))
        == required_columns

        for item in unique_constraints

    ):

        raise RuntimeError(
            "Duplicate usage protection missing."
        )

    print("[PASS] Duplicate usage protection verified")


    # ==========================================
    # VERIFY CHECK CONSTRAINTS
    # ==========================================

    constraints = inspector.get_check_constraints(
        "usage_counters"
    )

    constraint_names = {

        item["name"]

        for item in constraints

    }

    required_constraints = {

        "ck_usage_non_negative",

        "ck_usage_period_type",

        "ck_usage_resource",

        "ck_usage_resource_period",

        "ck_usage_period_dates"

    }

    if not required_constraints.issubset(
        constraint_names
    ):

        raise RuntimeError(
            "Required usage constraints missing."
        )

    print("[PASS] Usage security constraints verified")


    # ==========================================
    # VERIFY DATABASE INDEX
    # ==========================================

    indexes = inspector.get_indexes(
        "usage_counters"
    )

    if not any(

        item["name"] == "ix_usage_user_resource"

        for item in indexes

    ):

        raise RuntimeError(
            "Usage database index missing."
        )

    print("[PASS] Usage database index verified")

    print(
        f"Total Database Tables: {len(updated_tables)}"
    )


print("=" * 65)

print("USAGE DATABASE UPGRADE COMPLETED")

print("=" * 65)