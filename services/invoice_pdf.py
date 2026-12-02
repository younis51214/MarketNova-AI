from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable
)


# ==============================================
# BRAND COLORS
# ==============================================

NAVY = colors.HexColor("#0F172A")
CYAN = colors.HexColor("#0891B2")
GRAY = colors.HexColor("#64748B")
LIGHT = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#E2E8F0")
GREEN = colors.HexColor("#15803D")
WHITE = colors.white


# ==============================================
# SAFE TEXT FORMATTING
# ==============================================

def safe_text(value):

    return escape(str(value or ""))


# ==============================================
# PDF GENERATION ENGINE
# ==============================================

def generate_invoice_pdf(invoice):

    if not isinstance(invoice, dict):

        raise ValueError("Invalid invoice data.")

    if invoice.get("test_mode") is not True:

        raise ValueError(
            "Only test payment receipts are supported."
        )

    buffer = BytesIO()

    document = SimpleDocTemplate(

        buffer,

        pagesize=A4,

        rightMargin=20 * mm,

        leftMargin=20 * mm,

        topMargin=18 * mm,

        bottomMargin=22 * mm,

        title=invoice["invoice_number"],

        author="MarketNova AI",

        subject="Simulated Payment Receipt"

    )

    styles = getSampleStyleSheet()


    # ==========================================
    # CUSTOM TYPOGRAPHY
    # ==========================================

    styles.add(ParagraphStyle(

        name="BrandTitle",

        fontName="Helvetica-Bold",

        fontSize=24,

        leading=29,

        textColor=NAVY

    ))

    styles.add(ParagraphStyle(

        name="BrandTagline",

        fontName="Helvetica",

        fontSize=10,

        leading=15,

        textColor=GRAY

    ))

    styles.add(ParagraphStyle(

        name="InvoiceHeading",

        fontName="Helvetica-Bold",

        fontSize=23,

        leading=29,

        textColor=NAVY

    ))

    styles.add(ParagraphStyle(

        name="SectionHeading",

        fontName="Helvetica-Bold",

        fontSize=12,

        leading=18,

        textColor=CYAN

    ))

    styles.add(ParagraphStyle(

        name="InvoiceBody",

        fontName="Helvetica",

        fontSize=10,

        leading=16,

        textColor=NAVY,

        wordWrap="CJK"

    ))

    styles.add(ParagraphStyle(

        name="InvoiceMuted",

        fontName="Helvetica",

        fontSize=9,

        leading=14,

        textColor=GRAY

    ))

    styles.add(ParagraphStyle(

        name="PaymentStatus",

        fontName="Helvetica-Bold",

        fontSize=11,

        leading=16,

        textColor=GREEN,

        alignment=TA_RIGHT

    ))

    styles.add(ParagraphStyle(

        name="AmountTotal",

        fontName="Helvetica-Bold",

        fontSize=22,

        leading=28,

        textColor=CYAN,

        alignment=TA_RIGHT

    ))

    styles.add(ParagraphStyle(

        name="TableHeader",

        fontName="Helvetica-Bold",

        fontSize=10,

        leading=15,

        textColor=WHITE

    ))

    styles.add(ParagraphStyle(

        name="RightBody",

        parent=styles["InvoiceBody"],

        alignment=TA_RIGHT

    ))


    # ==========================================
    # DOCUMENT CONTENT
    # ==========================================

    story = []

    def paragraph(value, style="InvoiceBody"):

        return Paragraph(
            safe_text(value),
            styles[style]
        )


    # ==========================================
    # BRAND HEADER
    # ==========================================

    header = Table(

        [[

            [

                paragraph(
                    "MarketNova AI",
                    "BrandTitle"
                ),

                paragraph(
                    "Intelligence Beyond Data",
                    "BrandTagline"
                )

            ],

            paragraph(
                "TEST PAYMENT SUCCESSFUL",
                "PaymentStatus"
            )

        ]],

        colWidths=[105 * mm, 65 * mm]

    )

    header.setStyle(TableStyle([

        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        ("LEFTPADDING", (0, 0), (-1, -1), 0),

        ("RIGHTPADDING", (0, 0), (-1, -1), 0)

    ]))

    story.append(header)

    story.append(Spacer(1, 12 * mm))

    story.append(HRFlowable(

        width="100%",

        thickness=1.5,

        color=CYAN

    ))

    story.append(Spacer(1, 7 * mm))


    # ==========================================
    # INVOICE TITLE
    # ==========================================

    story.append(paragraph(

        "PAYMENT RECEIPT",

        "InvoiceHeading"

    ))

    story.append(paragraph(

        "SIMULATED PAYMENT - NOT A TAX INVOICE",

        "InvoiceMuted"

    ))

    story.append(Spacer(1, 8 * mm))


    # ==========================================
    # INVOICE AND CUSTOMER INFORMATION
    # ==========================================

    invoice_information = [

        paragraph(
            "RECEIPT DETAILS",
            "SectionHeading"
        ),

        paragraph("Invoice Number", "InvoiceMuted"),

        paragraph(invoice["invoice_number"]),

        Spacer(1, 3 * mm),

        paragraph("Transaction ID", "InvoiceMuted"),

        paragraph(invoice["transaction_id"]),

        Spacer(1, 3 * mm),

        paragraph("Payment Date", "InvoiceMuted"),

        paragraph(invoice["invoice_date"])

    ]

    customer_information = [

        paragraph(
            "BILLED TO",
            "SectionHeading"
        ),

        paragraph("Customer Name", "InvoiceMuted"),

        paragraph(invoice["customer_name"]),

        Spacer(1, 3 * mm),

        paragraph("Email Address", "InvoiceMuted"),

        paragraph(invoice["customer_email"])

    ]

    if invoice.get("customer_company"):

        customer_information.extend([

            Spacer(1, 3 * mm),

            paragraph("Company", "InvoiceMuted"),

            paragraph(invoice["customer_company"])

        ])

    if invoice.get("customer_country"):

        customer_information.extend([

            Spacer(1, 3 * mm),

            paragraph("Country", "InvoiceMuted"),

            paragraph(invoice["customer_country"])

        ])

    information_table = Table(

        [[

            invoice_information,

            customer_information

        ]],

        colWidths=[85 * mm, 85 * mm]

    )

    information_table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),

        ("VALIGN", (0, 0), (-1, -1), "TOP"),

        ("LEFTPADDING", (0, 0), (-1, -1), 12),

        ("RIGHTPADDING", (0, 0), (-1, -1), 12),

        ("TOPPADDING", (0, 0), (-1, -1), 12),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 12)

    ]))

    story.append(information_table)

    story.append(Spacer(1, 9 * mm))


    # ==========================================
    # SUBSCRIPTION DETAILS
    # ==========================================

    story.append(paragraph(

        "SUBSCRIPTION DETAILS",

        "SectionHeading"

    ))

    story.append(Spacer(1, 3 * mm))

    currency = invoice["currency"]

    payment_rows = [

        [

            paragraph("Description", "TableHeader"),

            paragraph("Billing", "TableHeader"),

            paragraph("Amount", "TableHeader")

        ],

        [

            paragraph(invoice["description"]),

            paragraph(invoice["billing_cycle"]),

            paragraph(

                f'{currency} {invoice["original_amount"]}',

                "RightBody"

            )

        ],

        [

            paragraph(

                f'Discount ({invoice["discount_percentage"]}%)'

            ),

            paragraph("-"),

            paragraph(

                f'-{currency} {invoice["discount_amount"]}',

                "RightBody"

            )

        ]

    ]

    payment_table = Table(

        payment_rows,

        colWidths=[85 * mm, 35 * mm, 50 * mm],

        repeatRows=1

    )

    payment_table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, 0), NAVY),

        ("BACKGROUND", (0, 1), (-1, -1), WHITE),

        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),

        ("TOPPADDING", (0, 0), (-1, -1), 12),

        ("LINEBELOW", (0, 1), (-1, -1), 0.5, BORDER)

    ]))

    story.append(payment_table)

    story.append(Spacer(1, 6 * mm))


    # ==========================================
    # TOTAL PAYMENT AMOUNT
    # ==========================================

    total_table = Table(

        [[

            paragraph(

                "TOTAL TEST PAYMENT",

                "SectionHeading"

            ),

            paragraph(

                f'{currency} {invoice["total_amount"]}',

                "AmountTotal"

            )

        ]],

        colWidths=[85 * mm, 85 * mm]

    )

    total_table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),

        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        ("TOPPADDING", (0, 0), (-1, -1), 12),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 12)

    ]))

    story.append(total_table)

    story.append(Spacer(1, 8 * mm))


    # ==========================================
    # PAYMENT INFORMATION
    # ==========================================

    story.append(paragraph(

        "PAYMENT INFORMATION",

        "SectionHeading"

    ))

    story.append(paragraph(

        f'Payment Method: {invoice["payment_method"]}'

    ))

    story.append(paragraph(

        f'Payment Status: {invoice["payment_status"]}'

    ))

    story.append(paragraph(

        f'Currency: {currency}'

    ))

    story.append(Spacer(1, 6 * mm))


    # ==========================================
    # TEST PAYMENT NOTICE
    # ==========================================

    notice_table = Table(

        [[

            paragraph(

                invoice["notice"],

                "InvoiceMuted"

            )

        ]],

        colWidths=[170 * mm]

    )

    notice_table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),

        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),

        ("LEFTPADDING", (0, 0), (-1, -1), 12),

        ("RIGHTPADDING", (0, 0), (-1, -1), 12),

        ("TOPPADDING", (0, 0), (-1, -1), 12),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 12)

    ]))

    story.append(notice_table)


    # ==========================================
    # PAGE FOOTER
    # ==========================================

    def draw_footer(canvas, doc):

        canvas.saveState()

        canvas.setStrokeColor(BORDER)

        canvas.line(

            20 * mm,

            17 * mm,

            190 * mm,

            17 * mm

        )

        canvas.setFont("Helvetica", 8)

        canvas.setFillColor(GRAY)

        canvas.drawString(

            20 * mm,

            12 * mm,

            "MarketNova AI | Simulated Payment Receipt"

        )

        canvas.drawRightString(

            190 * mm,

            12 * mm,

            f"Page {doc.page}"

        )

        canvas.restoreState()


    # ==========================================
    # BUILD PDF IN MEMORY
    # ==========================================

    document.build(

        story,

        onFirstPage=draw_footer,

        onLaterPages=draw_footer

    )

    buffer.seek(0)

    return buffer