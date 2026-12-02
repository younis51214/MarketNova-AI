
from pathlib import Path
from datetime import datetime
from jinja2 import Environment
import shutil

# ==========================================
# MARKETNOVA AI - OTP TEMPLATE REPAIR
# ==========================================

path = Path("templates/verify_email.html")

html = path.read_text(encoding="utf-8")

# Original JavaScript expressions

old_otp = (
    "Number({{ otp_remaining | default(300) | tojson }})"
)

old_resend = (
    "Number({{ resend_remaining | default(60) | tojson }})"
)

# Correct JavaScript expressions

new_otp = "Number(document.body.dataset.otpRemaining)"

new_resend = "Number(document.body.dataset.resendRemaining)"

# Correct HTML body attributes

new_body = """
<body
    data-otp-remaining="{{ otp_remaining | default(300) | int }}"
    data-resend-remaining="{{ resend_remaining | default(60) | int }}">
"""

# Check original template

if (
    html.count(old_otp) != 1
    or html.count(old_resend) != 1
    or html.count("<body>") != 1
):
    raise SystemExit(
        "Expected original template not found. "
        "No changes made."
    )

# Apply corrections

html = html.replace(old_otp, new_otp)

html = html.replace(old_resend, new_resend)

html = html.replace("<body>", new_body.strip())

# Validate Jinja template

Environment().parse(html)

# Create backup

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

backup = path.with_name(
    f"verify_email.html.{timestamp}.bak"
)

shutil.copy2(path, backup)

# Save corrected template

path.write_text(html, encoding="utf-8")

print("------------------------------------")
print("MARKETNOVA AI OTP TEMPLATE REPAIR")
print("------------------------------------")
print("Backup created successfully")
print("OTP timer corrected")
print("Resend timer corrected")
print("Jinja template validated")
print("Original design preserved")
print("------------------------------------")
print("OTP TEMPLATE REPAIR SUCCESSFUL")
print("------------------------------------")
