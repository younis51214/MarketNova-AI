import sys
import unittest

from tests.security_environment import (
    verify_database,
    cleanup
)

from tests.test_dataset_security import (
    DatasetSecurityTests
)

from tests.test_usage_security import (
    UsageSecurityTests
)

from tests.test_payment_security import (
    PaymentSecurityTests
)


def main():

    verify_database()

    print("=" * 65)

    print("MARKETNOVA AI - ADVANCED SECURITY AUDIT")

    print("Intelligence Beyond Data")

    print("=" * 65)

    print("[PASS] Isolated database verified")

    loader = unittest.TestLoader()

    suite = unittest.TestSuite()

    for test_class in (

        DatasetSecurityTests,

        UsageSecurityTests,

        PaymentSecurityTests
    ):

        suite.addTests(

            loader.loadTestsFromTestCase(
                test_class
            )
        )

    try:

        result = unittest.TextTestRunner(

            verbosity=2

        ).run(suite)

        total = result.testsRun

        failed = len(result.failures)

        errors = len(result.errors)

        skipped = len(result.skipped)

        passed = total - failed - errors - skipped

        percentage = (

            passed / total * 100

            if total else 0
        )

        print()

        print("=" * 65)

        print("ADVANCED SECURITY AUDIT SUMMARY")

        print("=" * 65)

        print("Total tests:", total)

        print("Passed:", passed)

        print("Failed:", failed)

        print("Errors:", errors)

        print("Skipped:", skipped)

        print(f"Pass rate: {percentage:.2f}%")

        successful = (

            result.wasSuccessful()

            and skipped == 0
        )

        if successful:

            print("ADVANCED SECURITY CHECKS PASSED")

        else:

            print("SECURITY REVIEW REQUIRED")

        print("=" * 65)

        return 0 if successful else 1

    finally:

        cleanup()

        print("[PASS] Temporary test storage removed")


if __name__ == "__main__":

    sys.exit(main())