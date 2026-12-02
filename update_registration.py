
from pathlib import Path
import shutil
import re
from jinja2 import Environment

# ==========================================
# MARKETNOVA AI
# AUTOMATIC REGISTRATION INTEGRATION
# ==========================================

path = Path("templates/register.html")

html = path.read_text(encoding="utf-8")

# VERIFY ORIGINAL HTML

if 'id="registerForm"' not in html:
    raise SystemExit("Original registration form not found.")

if "form.hidden_tag()" in html:
    raise SystemExit("Registration already updated.")

# CREATE ADDITIONAL BACKUP

backup = Path("templates/register.html.integration.bak")

if not backup.exists():
    shutil.copy2(path, backup)


def replace_once(old, new):

    global html

    if html.count(old) != 1:
        raise SystemExit(
            "Expected HTML section not found uniquely. "
            "Original file has not been changed."
        )

    html = html.replace(old, new, 1)


# ==========================================
# ADD CSRF SECURITY
# ==========================================

replace_once(
    'action="/register">',
    'action="/register">\n\n'
    '                {{ form.hidden_tag() }}'
)

# ==========================================
# ADD BACKEND NOTIFICATIONS
# ==========================================

messages = """
{% with messages = get_flashed_messages(with_categories=true) %}
    {% for category, message in messages %}
        <div class="form-message {{ 'success' if category == 'success' else 'error' }}"
             role="status">
            {{ message }}
        </div>
    {% endfor %}
{% endwith %}

"""

replace_once(
    '<form id="registerForm"',
    messages + '<form id="registerForm"'
)

# ==========================================
# SUCCESS MESSAGE STYLING
# ==========================================

replace_once(
    "</style>",
    """
    .form-message.success {
        display: block;
        background: #00d6b415;
        border: 1px solid #00d6b4;
        color: #00d6b4;
    }

    .register-btn:disabled {
        opacity: 0.65;
        cursor: wait;
    }

    </style>
    """
)

# ==========================================
# ADD OPTIONAL REGISTRATION FIELDS
# ==========================================

new_fields = """
<div class="form-group">

    <label for="middleName">
        Middle Name (Optional)
    </label>

    <div class="input-wrapper">

        <i class="fa-solid fa-user"></i>

        <input type="text"
               id="middleName"
               name="middle_name"
               value="{{ form.middle_name.data or '' }}"
               placeholder="Enter middle name"
               autocomplete="additional-name"
               maxlength="60">

    </div>

</div>

<div class="form-group">

    <label for="phoneNumber">
        Phone Number (Optional)
    </label>

    <div class="input-wrapper">

        <i class="fa-solid fa-phone"></i>

        <input type="tel"
               id="phoneNumber"
               name="phone_number"
               value="{{ form.phone_number.data or '' }}"
               placeholder="+923001234567"
               autocomplete="tel"
               maxlength="16"
               pattern="[+]?[0-9]{7,15}">

    </div>

</div>

"""

replace_once(
    "<!-- EMAIL ADDRESS -->",
    new_fields + "<!-- EMAIL ADDRESS -->"
)

# PRESERVE NON-PASSWORD VALUES AFTER ERRORS

for field in ["first_name", "last_name", "email"]:

    replace_once(
        f'name="{field}"',
        f'name="{field}"\n'
        + 'value="{{ form.'
        + field
        + ".data or '' }}\""
    )

# ALIGN PASSWORD LENGTH WITH BACKEND

html = html.replace(
    'maxlength="128"',
    'maxlength="72"'
)

# ==========================================
# ENABLE REAL FORM SUBMISSION
# ==========================================

new_submit = """
registerForm.addEventListener("submit", function (event) {

    formMessage.className = "form-message";

    if (!firstName.value.trim() ||
        !lastName.value.trim()) {

        event.preventDefault();

        showMessage(
            "Please enter your first and last name.",
            "error"
        );

        return;
    }

    if (!checkEmail()) {

        event.preventDefault();

        showMessage(
            "Please enter a valid email address.",
            "error"
        );

        return;
    }

    if (!updatePasswordStrength()) {

        event.preventDefault();

        showMessage(
            "Please complete all password requirements.",
            "error"
        );

        return;
    }

    if (new TextEncoder().encode(password.value).length > 72) {

        event.preventDefault();

        showMessage(
            "Password must not exceed 72 UTF-8 bytes.",
            "error"
        );

        return;
    }

    if (!checkPasswordMatch()) {

        event.preventDefault();

        showMessage(
            "Passwords do not match.",
            "error"
        );

        return;
    }

    if (!terms.checked) {

        event.preventDefault();

        showMessage(
            "Please accept the Terms and Privacy Policy.",
            "error"
        );

        return;
    }

    showMessage(
        "Creating your account. Please wait...",
        "info"
    );

    const button = registerForm.querySelector(
        'button[type="submit"]'
    );

    button.disabled = true;

    button.textContent = "Creating Account...";

});
"""

pattern = (
    r'registerForm\.addEventListener'
    r'\("submit", function \(event\) \{'
    r'.*?'
    r'\n\s*\}\);'
)

html, count = re.subn(
    pattern,
    lambda match: new_submit,
    html,
    flags=re.DOTALL
)

if count != 1:
    raise SystemExit(
        "Submit function not found uniquely. "
        "Original file has not been changed."
    )

# ==========================================
# UPDATE BRANDING
# ==========================================

html = html.replace(
    "MarketMind",
    "MarketNova"
)

# ==========================================
# UPDATE PRIVACY NOTICE
# ==========================================

old_privacy = (
    "This registration interface is currently "
    "a frontend demonstration. Account details "
    "are not submitted or stored by this form. "
    "A complete privacy policy will be prepared "
    "when database and account functionality "
    "are implemented."
)

new_privacy = (
    "MarketNova AI is an educational project "
    "under development. Registration details "
    "are stored in the local application database. "
    "Passwords are securely hashed. A complete "
    "privacy policy will be prepared before "
    "public deployment."
)

replace_once(old_privacy, new_privacy)

# ==========================================
# VALIDATE TEMPLATE BEFORE SAVING
# ==========================================

Environment().parse(html)

# ==========================================
# SAVE UPDATED REGISTRATION PAGE
# ==========================================

path.write_text(html, encoding="utf-8")

print("---------------------------------------")
print("MARKETNOVA AI REGISTRATION UPDATE")
print("---------------------------------------")
print("Original design preserved")
print("CSRF security added")
print("Middle name field added")
print("Phone number field added")
print("Backend notifications added")
print("Real form submission enabled")
print("Branding updated")
print("Privacy notice updated")
print("Template syntax validated")
print("---------------------------------------")
print("REGISTRATION UPDATE SUCCESSFUL")
print("---------------------------------------")
