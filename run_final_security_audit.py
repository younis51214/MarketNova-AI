import sys
import unittest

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

from tests.test_dataset_security import (
    DatasetSecurityTests
)

from tests.test_usage_security import (
    UsageSecurityTests
)

from tests.test_payment_security import (
    PaymentSecurityTests
)

from tests.test_forecast_security import (
    ForecastSecurityTests
)

from tests.test_subscription_expiry import (
    SubscriptionExpiryTests
)


def main():

    verify_database()

    print("=" * 65)

    print("MARKETNOVA AI")

    print("FINAL COMBINED SECURITY AUDIT")

    print("Intelligence Beyond Data")

    print("=" * 65)

    loader = unittest.TestLoader()

    suite = unittest.TestSuite()

    classes = (

        AccountIsolationTests,

        APISecurityTests,

        SubscriptionSecurityTests,

        DatasetSecurityTests,

        UsageSecurityTests,

        PaymentSecurityTests,

        ForecastSecurityTests,

        SubscriptionExpiryTests
    )

    for test_class in classes:

        # Run only tests declared directly in
        # each class to avoid inherited duplicates.

        names = sorted(

            name for name, method
            in vars(test_class).items()

            if name.startswith("test_")
            and callable(method)
        )

        for name in names:

            suite.addTest(
                test_class(name)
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

        print("FINAL SECURITY AUDIT SUMMARY")

        print("=" * 65)

        print("Total tests:", total)

        print("Passed:", passed)

        print("Failed:", failed)

        print("Errors:", errors)

        print("Skipped:", skipped)

        print(f"Pass rate: {percentage:.2f}%")

        if result.wasSuccessful() and not skipped:

            print("CONFIGURED SECURITY TESTS PASSED")

            return 0

        print("SECURITY REVIEW REQUIRED")

        return 1

    finally:

        cleanup()

        print("[PASS] Temporary test database removed.")


if __name__ == "__main__":

    sys.exit(main())