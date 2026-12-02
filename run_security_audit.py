import unittest
import sys


from tests.security_environment import (

    verify_database,

    cleanup
)


from tests.test_account_isolation import (
    AccountIsolationTests
)

from tests.test_api_security import (
    APISecurityTests
)

from tests.test_subscription_security import (
    SubscriptionSecurityTests
)


def main():

    verify_database()

    print("=" * 65)

    print("MARKETNOVA AI - SECURITY AUDIT")

    print("Intelligence Beyond Data")

    print("=" * 65)

    print("[PASS] Isolated test database verified.")

    print("[PASS] Original database excluded.")

    print("[PASS] Test payment mode disabled.")

    print()


    loader = unittest.TestLoader()

    suite = unittest.TestSuite()


    for test_class in (

        AccountIsolationTests,

        APISecurityTests,

        SubscriptionSecurityTests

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

        print("SECURITY AUDIT SUMMARY")

        print("=" * 65)

        print("Total tests:", total)

        print("Passed:", passed)

        print("Failed:", failed)

        print("Errors:", errors)

        print("Skipped:", skipped)

        print(f"Test pass rate: {percentage:.2f}%")


        if result.wasSuccessful() and not skipped:

            print("CONFIGURED SECURITY TESTS PASSED")

        else:

            print("SECURITY REVIEW REQUIRED")


        print("=" * 65)

        return 0 if (

            result.wasSuccessful() and not skipped

        ) else 1


    finally:

        cleanup()

        print("[PASS] Temporary test database removed.")


if __name__ == "__main__":

    sys.exit(main())