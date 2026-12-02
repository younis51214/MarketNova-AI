from pathlib import Path
from datetime import datetime
import sqlite3

from app import app
from extensions import db

from analysis_history_models import AnalysisHistory

from sqlalchemy import inspect


with app.app_context():

    engine = db.engine

    if engine.dialect.name != "sqlite":

        raise RuntimeError(
            "This migration supports SQLite only."
        )

    database = Path(engine.url.database)

    if not database.is_file():

        raise RuntimeError(
            "Existing database not found."
        )

    backup_dir = Path("instance/backups")

    backup_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    backup_path = backup_dir / (

        "before_analysis_history_"

        + datetime.now().strftime("%Y%m%d_%H%M%S_%f")

        + ".db"
    )

    with sqlite3.connect(database) as source:

        with sqlite3.connect(backup_path) as destination:

            source.backup(destination)

    print("[PASS] Database backup created.")

    inspector = inspect(engine)

    if "users" not in inspector.get_table_names():

        raise RuntimeError(
            "Existing users table not found."
        )

    AnalysisHistory.__table__.create(

        bind=engine,

        checkfirst=True
    )

    inspector = inspect(engine)

    assert "analysis_history" in inspector.get_table_names()

    print("[PASS] Analysis history table available.")

    columns = inspector.get_columns(
        "analysis_history"
    )

    print("[PASS] Database columns:", len(columns))

    print("Backup:", backup_path)

    print("ANALYSIS HISTORY DATABASE READY")