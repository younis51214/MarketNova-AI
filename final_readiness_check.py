import sys
import time
import json
import subprocess

from pathlib import Path
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parent

AUDIT_DIRECTORY = ROOT / "instance" / "audits"

AUDIT_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True
)


CHECKS = [

    ("Database Integrity",
     "database_optimizer.py"),

    ("Platform Performance",
     "performance_audit.py"),

    ("Forecast Engine",
     "test_advanced_forecast.py"),

    ("Forecast Mapping",
     "test_forecast_mapping.py"),

    ("Forecast CSV Export",
     "test_forecast_export.py"),

    ("Analysis History",
     "test_analysis_history.py"),

    ("Dataset History",
     "test_dataset_history.py"),

    ("Professional Report Viewer",
     "test_report_viewer.py"),

    ("Platform Integration",
     "final_platform_audit.py"),

    ("Complete Security Audit",
     "run_final_security_audit.py"),

    ("Production Readiness",
     "production_readiness.py")

]


def run_check(name, arguments):

    start = time.perf_counter()

    try:

        process = subprocess.run(

            [sys.executable, *arguments],

            cwd=ROOT,

            capture_output=True,

            text=True,

            encoding="utf-8",

            errors="replace",

            timeout=900

        )

        duration = round(
            time.perf_counter() - start,
            2
        )

        passed = process.returncode == 0

        return {

            "name": name,

            "status": (
                "PASS" if passed else "FAIL"
            ),

            "duration_seconds": duration,

            "exit_code": process.returncode,

            "output": (
                process.stdout
                + "\n"
                + process.stderr
            )

        }

    except subprocess.TimeoutExpired:

        return {

            "name": name,

            "status": "TIMEOUT",

            "duration_seconds": 900,

            "output": "Audit exceeded time limit."

        }

    except Exception as error:

        return {

            "name": name,

            "status": "ERROR",

            "output": str(error)

        }


def main():

    print("=" * 70)
    print("MARKETNOVA AI")
    print("FINAL PLATFORM READINESS AUDIT")
    print("Intelligence Beyond Data")
    print("=" * 70)

    results = []

    for name, filename in CHECKS:

        print(
            f"\nChecking: {name}",
            flush=True
        )

        if not (ROOT / filename).is_file():

            result = {

                "name": name,

                "status": "MISSING",

                "output": (
                    f"Required file missing: {filename}"
                )

            }

        else:

            result = run_check(
                name,
                [filename]
            )

        results.append(result)

        print(
            f"[{result['status']}] {name}",
            flush=True
        )

    dependency_result = run_check(

        "Python Dependencies",

        ["-m", "pip", "check"]

    )

    results.append(dependency_result)

    print(
        f"[{dependency_result['status']}] "
        "Python Dependencies"
    )

    total = len(results)

    passed = sum(

        result["status"] == "PASS"

        for result in results

    )

    remaining = total - passed

    percentage = round(
        passed / total * 100,
        2
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    report = {

        "application": "MarketNova AI",

        "phase": "9.7",

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "total_checks": total,

        "passed": passed,

        "review_required": remaining,

        "pass_rate": percentage,

        "automated_checks_passed": remaining == 0,

        "results": results

    }

    report_path = AUDIT_DIRECTORY / (
        f"readiness_{timestamp}.json"
    )

    report_path.write_text(

        json.dumps(
            report,
            indent=4,
            ensure_ascii=False
        ),

        encoding="utf-8"

    )

    print("\n" + "=" * 70)
    print("FINAL VERIFICATION SUMMARY")
    print("=" * 70)

    for result in results:

        print(
            f"[{result['status']}] "
            f"{result['name']}"
        )

    print("-" * 70)

    print(f"Total checks: {total}")
    print(f"Passed: {passed}")
    print(f"Review required: {remaining}")
    print(f"Pass rate: {percentage:.2f}%")

    print(f"\nReport: {report_path.name}")

    if remaining == 0:

        print("ALL AUTOMATED CHECKS PASSED")

    else:

        print("DEPLOYMENT REVIEW REQUIRED")

    return 0 if remaining == 0 else 1


if __name__ == "__main__":

    raise SystemExit(main())