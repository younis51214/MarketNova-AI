import time
import statistics
from pathlib import Path

from app import app
from extensions import db
from sqlalchemy import text


class PerformanceAudit:

    def __init__(self):

        self.results = []
        self.client = app.test_client()

    def record(self, name, passed, details):

        self.results.append({
            "name": name,
            "passed": passed,
            "details": details
        })

        status = "PASS" if passed else "REVIEW"

        print(f"[{status}] {name}: {details}")

    def check_pages(self):

        print("\nPUBLIC PAGE PERFORMANCE")
        print("-" * 65)

        routes = [
            "/",
            "/login",
            "/register",
            "/features",
            "/solutions",
            "/pricing",
            "/resources",
            "/contact",
            "/health"
        ]

        for route in routes:

            durations = []
            statuses = []

            for _ in range(3):

                start = time.perf_counter()

                response = self.client.get(route)

                duration = (
                    time.perf_counter() - start
                ) * 1000

                durations.append(duration)
                statuses.append(response.status_code)

            average = statistics.mean(durations)

            passed = (
                all(status == 200 for status in statuses)
                and average < 1000
            )

            self.record(
                route,
                passed,
                f"{average:.2f} ms | HTTP {statuses}"
            )

    def check_database(self):

        print("\nDATABASE PERFORMANCE")
        print("-" * 65)

        with app.app_context():

            durations = []

            for _ in range(10):

                start = time.perf_counter()

                db.session.execute(
                    text("SELECT 1")
                ).scalar()

                durations.append(
                    (time.perf_counter() - start) * 1000
                )

            average = statistics.mean(durations)

            self.record(
                "Database connection",
                average < 100,
                f"{average:.2f} ms"
            )

            db.session.rollback()
            db.session.remove()

    def check_static_files(self):

        print("\nSTATIC FILE PERFORMANCE")
        print("-" * 65)

        directory = Path(app.static_folder)

        if not directory.is_dir():

            self.record(
                "Static directory",
                False,
                "Directory not found"
            )

            return

        extensions = {
            ".js", ".css", ".png", ".jpg",
            ".jpeg", ".svg", ".webp", ".woff2"
        }

        files = [
            file for file in directory.rglob("*")
            if file.is_file()
            and file.suffix.lower() in extensions
        ]

        total_size = sum(
            file.stat().st_size for file in files
        )

        print(f"Total static files: {len(files)}")

        print(
            f"Total static size: "
            f"{total_size / 1024 / 1024:.2f} MB"
        )

        largest = sorted(
            files,
            key=lambda file: file.stat().st_size,
            reverse=True
        )[:10]

        for file in largest:

            size = file.stat().st_size / 1024

            print(
                f"{file.relative_to(directory)}: "
                f"{size:.2f} KB"
            )

        large_files = [
            file for file in files
            if file.stat().st_size > 1024 * 1024
        ]

        self.record(
            "Static asset size",
            not large_files,
            f"{len(large_files)} files above 1 MB"
        )

    def check_protected_pages(self):

        print("\nPROTECTED PAGE PERFORMANCE")
        print("-" * 65)

        routes = [
            "/dashboard",
            "/intelligence-tools",
            "/dataset-analyzer",
            "/predictive-intelligence",
            "/analysis-history"
        ]

        for route in routes:

            start = time.perf_counter()

            response = self.client.get(route)

            duration = (
                time.perf_counter() - start
            ) * 1000

            self.record(
                route,
                response.status_code in (302, 401, 403),
                f"HTTP {response.status_code} | "
                f"{duration:.2f} ms"
            )

    def run(self):

        print("=" * 65)
        print("MARKETNOVA AI")
        print("PLATFORM PERFORMANCE AUDIT")
        print("Intelligence Beyond Data")
        print("=" * 65)

        self.check_pages()
        self.check_database()
        self.check_static_files()
        self.check_protected_pages()

        total = len(self.results)

        passed = sum(
            result["passed"]
            for result in self.results
        )

        review = total - passed

        print("\n" + "=" * 65)
        print("PERFORMANCE AUDIT SUMMARY")
        print("=" * 65)

        print(f"Total checks: {total}")
        print(f"Passed: {passed}")
        print(f"Review required: {review}")

        print(
            f"Pass rate: "
            f"{passed / total * 100:.2f}%"
        )

        return review == 0


if __name__ == "__main__":

    audit = PerformanceAudit()

    raise SystemExit(
        0 if audit.run() else 1
    )