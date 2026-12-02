from app import app

from payment_models import PaymentTransaction

from services.invoice_service import (
    validate_transaction_id,
    generate_invoice_number,
    generate_invoice_data,
    verify_payment_integrity
)

from services.invoice_pdf import (
    generate_invoice_pdf
)


# ==============================================
# TEST CONFIGURATION
# ==============================================

passed = 0
failed = 0
skipped = 0


def check(name, condition):

    global passed, failed

    if condition:

        passed += 1
        print(f"[PASS] {name}")

    else:

        failed += 1
        print(f"[FAIL] {name}")


def skip(name):

    global skipped

    skipped += 1

    print(f"[SKIP] {name}")


print("=" * 65)
print("MARKETNOVA AI - INVOICE SECURITY TEST")
print("=" * 65)


with app.app_context():

    client = app.test_client()

    valid_id = "MN-" + "A" * 32


    # ==========================================
    # ROUTE VERIFICATION
    # ==========================================

    routes = {
        rule.rule
        for rule in app.url_map.iter_rules()
    }

    check(
        "Invoice view route registered",
        "/invoice/<transaction_id>" in routes
    )

    check(
        "PDF download route registered",
        "/invoice/<transaction_id>/download"
        in routes
    )


    # ==========================================
    # TRANSACTION ID VALIDATION
    # ==========================================

    check(
        "Valid transaction ID accepted",
        validate_transaction_id(valid_id)
    )

    invalid_ids = [

        "",

        None,

        "INVALID",

        "../app.py",

        "../../.env",

        "MN-123",

        "MN-" + "Z" * 32

    ]

    for invalid_id in invalid_ids:

        check(
            f"Invalid reference rejected: {invalid_id}",
            not validate_transaction_id(invalid_id)
        )


    # ==========================================
    # INVOICE NUMBER VERIFICATION
    # ==========================================

    invoice_number = generate_invoice_number(
        valid_id
    )

    check(
        "Invoice reference format correct",
        invoice_number == f"INV-{valid_id}"
    )

    check(
        "Invoice reference remains consistent",
        invoice_number ==
        generate_invoice_number(valid_id)
    )


    # ==========================================
    # UNAUTHORIZED ACCESS
    # ==========================================

    view_url = f"/invoice/{valid_id}"

    download_url = (
        f"/invoice/{valid_id}/download"
    )

    response = client.get(
        view_url,
        follow_redirects=False
    )

    check(
        "Guest invoice access blocked",
        response.status_code in (
            302, 303, 401, 403
        )
    )

    check(
        "Invoice cache protection enabled",
        "no-store" in response.headers.get(
            "Cache-Control", ""
        )
    )

    check(
        "Invoice clickjacking protection",
        response.headers.get(
            "X-Frame-Options"
        ) == "DENY"
    )

    check(
        "Invoice referrer privacy",
        response.headers.get(
            "Referrer-Policy"
        ) == "no-referrer"
    )

    response = client.get(
        download_url,
        follow_redirects=False
    )

    check(
        "Guest PDF download blocked",
        response.status_code in (
            302, 303, 401, 403
        )
    )


    # ==========================================
    # DATABASE TRANSACTION VERIFICATION
    # ==========================================

    transaction = (
        PaymentTransaction.query.filter_by(

            payment_status="succeeded",

            payment_mode="test"

        ).first()
    )

    if transaction is None:

        skip(
            "Database invoice tests: "
            "No successful test payment found."
        )

    else:

        owner_id = transaction.user_id

        transaction_id = (
            transaction.transaction_id
        )

        check(
            "Transaction amount integrity",
            verify_payment_integrity(transaction)
        )

        invoice = generate_invoice_data(

            owner_id,

            transaction_id

        )

        check(
            "Invoice owner data available",
            invoice is not None
        )

        unauthorized_invoice = (
            generate_invoice_data(

                -1,

                transaction_id

            )
        )

        check(
            "Unauthorized invoice retrieval blocked",
            unauthorized_invoice is None
        )

        if invoice is not None:

            check(
                "Invoice transaction ID correct",
                invoice["transaction_id"]
                == transaction_id
            )

            check(
                "Invoice payment amount correct",
                invoice["total_amount"]
                == format(
                    transaction.total_amount,
                    ".2f"
                )
            )

            check(
                "Invoice test mode enabled",
                invoice["test_mode"] is True
            )

            check(
                "Simulated payment notice available",
                "No real money" in invoice["notice"]
            )


            # ==================================
            # PDF GENERATION TEST
            # ==================================

            try:

                pdf_buffer = generate_invoice_pdf(
                    invoice
                )

                pdf_data = pdf_buffer.getvalue()

                check(
                    "PDF generated successfully",
                    len(pdf_data) > 1000
                )

                check(
                    "Valid PDF file signature",
                    pdf_data.startswith(b"%PDF-")
                )

                check(
                    "PDF document end marker",
                    pdf_data.rstrip().endswith(
                        b"%%EOF"
                    )
                )

                pdf_buffer.close()

            except Exception as error:

                check(
                    "PDF generation",
                    False
                )

                print(
                    f"PDF Error: {error}"
                )

        else:

            skip(
                "PDF checks: Invoice unavailable."
            )


    # ==========================================
    # TEMPLATE VALIDATION
    # ==========================================

    templates = [

        "invoice.html",

        "payment_history.html",

        "payment_success.html"

    ]

    for template in templates:

        try:

            app.jinja_env.get_template(
                template
            )

            check(
                f"Template valid: {template}",
                True
            )

        except Exception as error:

            check(
                f"Template valid: {template}",
                False
            )

            print(error)


# ==============================================
# FINAL TEST REPORT
# ==============================================

print("=" * 65)

print(f"Total Executed : {passed + failed}")

print(f"Passed         : {passed}")

print(f"Failed         : {failed}")

print(f"Skipped Groups : {skipped}")

print("=" * 65)

if failed > 0:

    print("INVOICE SYSTEM REVIEW REQUIRED")

    raise SystemExit(1)

elif skipped > 0:

    print("EXECUTED CHECKS PASSED")
    print("SOME CHECKS REMAIN UNVERIFIED")

else:

    print("ALL EXECUTED INVOICE CHECKS PASSED")