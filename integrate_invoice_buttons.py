import re
import shutil

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


# ==============================================
# FILE CONFIGURATION
# ==============================================

history_file = Path(
    "templates/payment_history.html"
)

success_file = Path(
    "templates/payment_success.html"
)

history_code = history_file.read_text(
    encoding="utf-8"
)

success_code = success_file.read_text(
    encoding="utf-8"
)


# ==============================================
# INVOICE BUTTON DESIGN
# ==============================================

invoice_css = """
<style id="mn-invoice-button-styles">

    .mn-invoice-actions {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-top: 12px;
    }

    .mn-invoice-button {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 9px 15px;
        border-radius: 8px;
        font-size: 13px;
        font-weight: 600;
        text-decoration: none;
        transition: 0.2s ease;
        border: 1px solid #0891b2;
        color: #22d3ee;
        background: rgba(8, 145, 178, 0.10);
    }

    .mn-invoice-button:hover {
        background: rgba(8, 145, 178, 0.22);
        border-color: #22d3ee;
    }

    .mn-invoice-primary {
        background: #0891b2;
        color: #ffffff;
    }

    .mn-invoice-primary:hover {
        background: #0e7490;
        color: #ffffff;
    }

    .mn-invoice-button:focus-visible {
        outline: 2px solid #22d3ee;
        outline-offset: 3px;
    }

    @media (max-width: 600px) {

        .mn-invoice-actions {
            flex-direction: column;
            align-items: stretch;
        }

    }

</style>
"""


# ==============================================
# INVOICE ACTION BUTTONS
# ==============================================

def build_invoice_buttons(variable):

    if not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*",
        variable
    ):

        raise RuntimeError(
            "Invalid transaction variable."
        )

    return """
<div class="mn-invoice-actions">

    <a class="mn-invoice-button mn-invoice-primary"
       href="{{ url_for('invoice.view_invoice', transaction_id=VARIABLE.transaction_id) }}">

        View Invoice

    </a>

    <a class="mn-invoice-button"
       href="{{ url_for('invoice.download_invoice', transaction_id=VARIABLE.transaction_id) }}">

        Download PDF

    </a>

</div>
""".replace("VARIABLE", variable)


# ==============================================
# ADD CSS SAFELY
# ==============================================

def add_invoice_css(content):

    if 'id="mn-invoice-button-styles"' in content:

        return content

    if content.count("</head>") != 1:

        raise RuntimeError(
            "Template head location not found."
        )

    return content.replace(

        "</head>",

        invoice_css + "\n</head>",

        1

    )


# ==============================================
# PAYMENT HISTORY INTEGRATION
# ==============================================

if "invoice.view_invoice" not in history_code:

    pattern = (
        r'<a\b[^>]*'
        r"url_for\(\s*['\"]"
        r"payment\.payment_success"
        r"['\"]\s*,\s*"
        r"transaction_id\s*=\s*"
        r"([A-Za-z_][A-Za-z0-9_]*)"
        r"\.transaction_id\s*\)"
        r"[^>]*>"
        r"(?:(?!</a>).)*"
        r"</a>"
    )

    def add_history_buttons(match):

        original_link = match.group(0)

        variable = match.group(1)

        return (

            original_link

            + "\n"

            + "{% if "

            + variable

            + '.payment_status == "succeeded" %}\n'

            + build_invoice_buttons(variable)

            + "\n{% endif %}\n"

        )

    history_code, count = re.subn(

        pattern,

        add_history_buttons,

        history_code,

        flags=re.DOTALL

    )

    if count != 1:

        raise RuntimeError(

            f"Expected one transaction details link, "
            f"found {count}. No files changed."

        )


# ==============================================
# PAYMENT SUCCESS INTEGRATION
# ==============================================

if "invoice.view_invoice" not in success_code:

    pattern = (
        r'<a\b[^>]*href\s*=\s*'
        r'["\']'
        r'(?:/dashboard|'
        r'\{\{\s*url_for\('
        r'["\']dashboard["\']'
        r'\)\s*\}\})'
        r'["\'][^>]*>'
        r'(?:(?!</a>).)*'
        r'</a>'
    )

    matches = list(

        re.finditer(

            pattern,

            success_code,

            flags=re.DOTALL

        )

    )

    if not matches:

        raise RuntimeError(

            "Dashboard button not found "
            "in payment success template."

        )

    # Insert before the last Dashboard link.

    position = matches[-1].start()

    success_code = (

        success_code[:position]

        + build_invoice_buttons("transaction")

        + "\n"

        + success_code[position:]

    )


# ==============================================
# ADD INVOICE STYLES
# ==============================================

history_code = add_invoice_css(history_code)

success_code = add_invoice_css(success_code)

updates = {

    history_file: history_code,

    success_file: success_code

}


# ==============================================
# VALIDATE UPDATED TEMPLATES
# ==============================================

environment = Environment()

for file, content in updates.items():

    environment.parse(content)

    if "invoice.view_invoice" not in content:

        raise RuntimeError(
            f"Invoice view link missing: {file}"
        )

    if "invoice.download_invoice" not in content:

        raise RuntimeError(
            f"Invoice download link missing: {file}"
        )


# ==============================================
# AUTOMATIC BACKUPS
# ==============================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

backups = {}

for file in updates:

    backup = file.with_name(

        file.name

        + f".invoice_{timestamp}.bak"

    )

    shutil.copy2(file, backup)

    backups[file] = backup


# ==============================================
# SAVE UPDATED FILES
# ==============================================

try:

    for file, content in updates.items():

        file.write_text(

            content,

            encoding="utf-8"

        )

except Exception:

    for file, backup in backups.items():

        shutil.copy2(backup, file)

    raise


# ==============================================
# INTEGRATION REPORT
# ==============================================

print("=" * 60)

print("MARKETNOVA AI - INVOICE BUTTONS INTEGRATION")

print("=" * 60)

print("Template Backups: Created")

print("Payment History Invoice Buttons: Added")

print("Payment Success Invoice Buttons: Added")

print("View Invoice: Connected")

print("Download PDF: Connected")

print("Template Syntax: Valid")

print("=" * 60)

print("Invoice Buttons Integration Completed")