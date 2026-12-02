
from flask import current_app
from flask_mail import Message
from extensions import mail
from markupsafe import escape


# ==========================================
# MARKETNOVA AI
# PROFESSIONAL EMAIL SERVICE
# ==========================================

def send_verification_email(email, name, otp):

    app_name = current_app.config.get(
        "APP_NAME", "MarketNova AI"
    )

    expiry = current_app.config.get(
        "OTP_EXPIRY_MINUTES", 5
    )

    safe_name = escape(name)
    safe_otp = escape(str(otp))
    safe_app = escape(app_name)

    subject = f"{app_name} - Email Verification"

    body = f"""
Hello {name},

Welcome to {app_name}!

Your email verification code is:

{otp}

This code expires in {expiry} minutes.

Do not share this code with anyone.

If you did not request this verification,
you can ignore this email.

Regards,
MarketNova AI Security Team
"""

    html = f"""
    <html>
    <body style="margin:0;padding:25px;
                 background:#f1f5f9;
                 font-family:Arial,sans-serif;">

        <div style="max-width:550px;
                    margin:auto;
                    background:#0f172a;
                    border-radius:16px;
                    padding:35px;
                    color:#ffffff;">

            <h1 style="color:#22d3ee;
                       text-align:center;">
                {safe_app}
            </h1>

            <p style="text-align:center;
                      color:#94a3b8;">
                Intelligence Beyond Data
            </p>

            <hr style="border:0;
                       border-top:1px solid #334155;">

            <h2>Email Verification</h2>

            <p>Hello {safe_name},</p>

            <p>Welcome to MarketNova AI.
               Use the verification code below
               to verify your email address.</p>

            <div style="background:#1e293b;
                        border:1px solid #22d3ee;
                        border-radius:12px;
                        padding:25px;
                        margin:25px 0;
                        text-align:center;">

                <div style="font-size:36px;
                            font-weight:bold;
                            letter-spacing:8px;
                            color:#22d3ee;">
                    {safe_otp}
                </div>

            </div>

            <p style="color:#fbbf24;">
                This code expires in {expiry} minutes.
            </p>

            <p>For your security, do not share
               this verification code with anyone.</p>

            <p style="color:#94a3b8;
                      font-size:13px;">
                If you did not request this code,
                you can safely ignore this email.
            </p>

            <hr style="border:0;
                       border-top:1px solid #334155;">

            <p style="text-align:center;
                      color:#94a3b8;
                      font-size:12px;">
                MarketNova AI | Security Team
            </p>

        </div>

    </body>
    </html>
    """

    message = Message(
        subject=subject,
        recipients=[email],
        body=body,
        html=html
    )

    try:

        mail.send(message)

        return True

    except Exception:

        current_app.logger.error(
            "Verification email delivery failed."
        )

        return False
