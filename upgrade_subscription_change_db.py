# ==============================================
# MARKETNOVA AI
# SAFE SUBSCRIPTION DATABASE UPGRADE
# ==============================================

import sqlite3

from pathlib import Path
from datetime import datetime

from sqlalchemy import inspect

from app import app
from extensions import db

from subscription_change_models import (
    SubscriptionChange
)


def upgrade_database():

    with app.app_context():

        if db.engine.dialect.name != "sqlite":

            raise RuntimeError(
                "This migration supports SQLite only."
            )

        database_path = Path(
            db.engine.url.database
        ).resolve()

        if not database_path.is_file():

            raise RuntimeError(
                "Existing database not found."
            )

        inspector = inspect(db.engine)

        existing_tables = set(
            inspector.get_table_names()
        )

        required_tables = {

            "users",

            "demo_subscriptions",

            "payment_transactions"

        }

        if not required_tables.issubset(
            existing_tables
        ):

            raise RuntimeError(
                "Required database tables missing."
            )

        for table in required_tables:

            primary_key = inspector.get_pk_constraint(
                table
            ).get("constrained_columns")

            if primary_key != ["id"]:

                raise RuntimeError(
                    f"Unexpected primary key: {table}"
                )

        print("[PASS] Existing database verified.")

        # ======================================
        # SAFE DATABASE BACKUP
        # ======================================

        backup_directory = (
            Path(app.instance_path)
            / "backups"
        )

        backup_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        backup_path = backup_directory / (

            "before_subscription_changes_"

            + datetime.now().strftime(
                "%Y%m%d_%H%M%S_%f"
            )

            + ".db"

        )

        source = sqlite3.connect(
            str(database_path)
        )

        destination = sqlite3.connect(
            str(backup_path)
        )

        try:

            integrity = source.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if integrity != "ok":

                raise RuntimeError(
                    "Database integrity check failed."
                )

            source.backup(destination)

            backup_integrity = destination.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if backup_integrity != "ok":

                raise RuntimeError(
                    "Backup integrity check failed."
                )

        finally:

            destination.close()

            source.close()

        print("[PASS] Database backup created.")

        # ======================================
        # CREATE NEW TABLE
        # ======================================

        with db.engine.begin() as connection:

            SubscriptionChange.__table__.create(

                bind=connection,

                checkfirst=True

            )

        inspector = inspect(db.engine)

        updated_tables = set(
            inspector.get_table_names()
        )

        if "subscription_changes" not in updated_tables:

            raise RuntimeError(
                "Subscription change table missing."
            )

        if not existing_tables.issubset(
            updated_tables
        ):

            raise RuntimeError(
                "Existing table verification failed."
            )

        indexes = inspector.get_indexes(
            "subscription_changes"
        )

        unique_index = next(

            (
                index for index in indexes

                if index["name"]
                == "uq_pending_subscription_change"
            ),

            None

        )

        if not unique_index or not unique_index["unique"]:

            raise RuntimeError(
                "Duplicate request protection missing."
            )

        print("[PASS] Subscription change table ready.")

        print("[PASS] Existing tables preserved.")

        print("[PASS] Unique pending-request index verified.")

        print(
            "Total database tables:",
            len(updated_tables)
        )

        print("=" * 55)

        print(
            "SUBSCRIPTION CHANGE DATABASE READY"
        )

        print("=" * 55)


if __name__ == "__main__":

    upgrade_database()