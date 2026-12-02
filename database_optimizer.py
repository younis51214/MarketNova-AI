from pathlib import Path
import sqlite3
from contextlib import closing


DATABASE = Path(
    "instance/marketnova.db"
).resolve()


def audit_database():

    print("=" * 65)
    print("MARKETNOVA AI")
    print("DATABASE OPTIMIZATION AUDIT")
    print("Intelligence Beyond Data")
    print("=" * 65)

    if not DATABASE.is_file():
        raise FileNotFoundError(
            "MarketNova database not found."
        )

    size = DATABASE.stat().st_size

    print(f"Database: {DATABASE.name}")
    print(f"Size: {size / 1024 / 1024:.2f} MB")

    with closing(sqlite3.connect(
        DATABASE.as_uri() + "?mode=ro",
        uri=True,
        timeout=10
    )) as connection:

        connection.execute("PRAGMA query_only = ON")

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        if integrity != [("ok",)]:
            raise RuntimeError(
                "Database integrity check failed."
            )

        print("[PASS] Database integrity")

        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        print(
            f"Foreign key violations: {len(violations)}"
        )

        tables = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()

        print(f"Total tables: {len(tables)}")

        print("\nDATABASE TABLES")
        print("-" * 65)

        for (table,) in tables:

            safe_name = '"' + table.replace(
                '"', '""'
            ) + '"'

            count = connection.execute(
                f"SELECT COUNT(*) FROM {safe_name}"
            ).fetchone()[0]

            indexes = connection.execute(
                f"PRAGMA index_list({safe_name})"
            ).fetchall()

            print(
                f"{table}: "
                f"{count} records | "
                f"{len(indexes)} indexes"
            )

            for index in indexes:
                print(f"    Index: {index[1]}")

        page_count = connection.execute(
            "PRAGMA page_count"
        ).fetchone()[0]

        page_size = connection.execute(
            "PRAGMA page_size"
        ).fetchone()[0]

        free_pages = connection.execute(
            "PRAGMA freelist_count"
        ).fetchone()[0]

        journal = connection.execute(
            "PRAGMA journal_mode"
        ).fetchone()[0]

        print("\nDATABASE PERFORMANCE")
        print("-" * 65)

        print(f"Journal mode: {journal}")
        print(f"Total pages: {page_count}")
        print(f"Page size: {page_size} bytes")
        print(f"Unused pages: {free_pages}")

        print(
            "Reclaimable space: "
            f"{free_pages * page_size / 1024:.2f} KB"
        )

        if violations:
            raise RuntimeError(
                "Foreign key review required."
            )

        print("\n[PASS] Database audit completed")
        print("[PASS] Original records unchanged")
        print("[PASS] Read-only inspection completed")


if __name__ == "__main__":
    audit_database()