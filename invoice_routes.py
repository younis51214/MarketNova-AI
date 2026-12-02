from flask import (
    Blueprint,
    render_template,
    abort,
    send_file
)

from flask_login import (
    current_user,
    login_required
)

from extensions import limiter

from services.invoice_service import (
    generate_invoice_data,
    validate_transaction_id
)

from services.invoice_pdf import (
    generate_invoice_pdf
)


# ==============================================
# INVOICE BLUEPRINT
# ==============================================

invoice_bp = Blueprint(
    "invoice",
    __name__
)


# ==============================================
# SECURE ACCOUNT VERIFICATION
# ==============================================

def verify_invoice_account():

    if not current_user.is_authenticated:
        abort(401)

    if not current_user.is_active:
        abort(403)

    if not current_user.email_verified:
        abort(403)


# ==============================================
# SECURE INVOICE RETRIEVAL
# ==============================================

def get_secure_invoice(transaction_id):

    verify_invoice_account()

    if not validate_transaction_id(
        transaction_id
    ):
        abort(404)

    invoice = generate_invoice_data(

        user_id=current_user.id,

        transaction_id=transaction_id

    )

    if invoice is None:
        abort(404)

    return invoice


# ==============================================
# VIEW INVOICE
# ==============================================

@invoice_bp.get("/invoice/<transaction_id>")
@login_required
@limiter.limit("30 per minute")
def view_invoice(transaction_id):

    invoice = get_secure_invoice(
        transaction_id
    )

    return render_template(

        "invoice.html",

        invoice=invoice

    )


# ==============================================
# DOWNLOAD PDF INVOICE
# ==============================================

@invoice_bp.get("/invoice/<transaction_id>/download")
@login_required
@limiter.limit("10 per minute")
def download_invoice(transaction_id):

    invoice = get_secure_invoice(
        transaction_id
    )

    pdf_buffer = generate_invoice_pdf(
        invoice
    )

    filename = (
        f'{invoice["invoice_number"]}.pdf'
    )

    response = send_file(

        pdf_buffer,

        mimetype="application/pdf",

        as_attachment=True,

        download_name=filename,

        conditional=False,

        etag=False,

        max_age=0

    )

    return response


# ==============================================
# INVOICE SECURITY HEADERS
# ==============================================

@invoice_bp.after_request
def secure_invoice_response(response):

    response.headers["Cache-Control"] = (
        "no-store, no-cache, "
        "must-revalidate, private"
    )

    response.headers["Pragma"] = "no-cache"

    response.headers["Expires"] = "0"

    response.headers[
        "X-Content-Type-Options"
    ] = "nosniff"

    response.headers[
        "X-Frame-Options"
    ] = "DENY"

    response.headers[
        "Referrer-Policy"
    ] = "no-referrer"

    response.headers[
        "X-Robots-Tag"
    ] = "noindex, nofollow, noarchive"

    response.headers[
        "Permissions-Policy"
    ] = (
        "camera=(), "
        "microphone=(), "
        "geolocation=()"
    )

    return response