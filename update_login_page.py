
from pathlib import Path
from datetime import datetime
from jinja2 import Environment
import shutil
import re


# ==========================================
# MARKETNOVA AI - LOGIN PAGE INTEGRATION
# Intelligence Beyond Data
# ==========================================

login_path = Path("templates/login.html")

register_path = Path("templates/register.html")

html = login_path.read_text(encoding="utf-8")

register_html = register_path.read_text(
    encoding="utf-8"
)


# PREVENT DUPLICATE INTEGRATION

if 'id="captchaInput"' in html:

    raise SystemExit(
        "Login CAPTCHA already exists."
    )


# ==========================================
# FIND EXISTING LOGIN FORM
# ==========================================

form_match = re.search(
    r'<form\b[^>]*\bid=["\']loginForm["\'][^>]*>',
    html,
    re.IGNORECASE | re.DOTALL
)

if not form_match:

    raise SystemExit(
        "Login form not found. No changes made."
    )


# CONNECT LOGIN FORM TO FLASK

new_form = '''
<form id="loginForm"
      method="POST"
      action="{{ url_for('login') }}">

    {{ form.hidden_tag() }}

    {% with messages = get_flashed_messages(
        with_categories=true
    ) %}

        {% for category, message in messages %}

            <div class="mn-login-alert {{ category }}"
                 role="alert">

                {{ message }}

            </div>

        {% endfor %}

    {% endwith %}

'''

html = (
    html[:form_match.start()]
    + new_form
    + html[form_match.end():]
)


# ==========================================
# CONNECT EMAIL AND PASSWORD INPUTS
# ==========================================

def update_input(source, field_name, attributes):

    pattern = (
        r'<input\b[^>]*\bname=["\']'
        + re.escape(field_name)
        + r'["\'][^>]*>'
    )

    matches = list(
        re.finditer(
            pattern,
            source,
            re.IGNORECASE | re.DOTALL
        )
    )

    if len(matches) != 1:

        raise SystemExit(
            f"Field {field_name} not found uniquely."
        )

    match = matches[0]

    tag = match.group(0)

    for name, value in attributes.items():

        tag = re.sub(
            r'\s+' + re.escape(name)
            + r'\s*=\s*(?:"[^"]*"|\'[^\']*\')',
            "",
            tag,
            flags=re.IGNORECASE
        )

        tag = tag.rstrip("> /")

        tag += f' {name}="{value}">'

    return (
        source[:match.start()]
        + tag
        + source[match.end():]
    )


html = update_input(
    html,
    "email",
    {
        "autocomplete": "username",
        "maxlength": "254",
        "value": "{{ form.email.data or '' }}"
    }
)

html = update_input(
    html,
    "password",
    {
        "autocomplete": "current-password",
        "maxlength": "72",
        "value": ""
    }
)


# ==========================================
# REUSE APPROVED REGISTRATION CAPTCHA
# ==========================================

captcha_css = re.search(
    r'<style>\s*\.mn-captcha-box\s*\{.*?</style>',
    register_html,
    re.DOTALL
)

captcha_html = re.search(
    r'<!-- MARKETNOVA AI CAPTCHA SECURITY -->'
    r'.*?(?=<!-- TERMS AND PRIVACY -->)',
    register_html,
    re.DOTALL
)

captcha_js = re.search(
    r'<script>\s*\(function\s*\(\)\s*\{'
    r'\s*const image = document.getElementById'
    r'\("captchaImage"\);.*?</script>',
    register_html,
    re.DOTALL
)

if not all([
    captcha_css,
    captcha_html,
    captcha_js
]):

    raise SystemExit(
        "Registration CAPTCHA components not found. "
        "No changes made."
    )


# ==========================================
# INSERT CAPTCHA BEFORE SIGN IN BUTTON
# ==========================================

form_start = html.index('<form id="loginForm"')

form_end = html.index("</form>", form_start)

form_section = html[form_start:form_end]

submit_button = re.search(
    r'<button\b[^>]*\btype=["\']submit["\'][^>]*>',
    form_section,
    re.IGNORECASE | re.DOTALL
)

if not submit_button:

    raise SystemExit(
        "Sign In button not found."
    )

position = form_start + submit_button.start()

html = (
    html[:position]
    + captcha_html.group(0)
    + "\n"
    + html[position:]
)


# ==========================================
# REMOVE TEMPORARY LOGIN DEMONSTRATION
# ==========================================

demo_pattern = (
    r'document\.getElementById\("loginForm"\)'
    r'\s*\.addEventListener\("submit",'
    r'\s*function\s*\(event\)\s*\{'
    r'.*?\}\);'
)

html, removed = re.subn(
    demo_pattern,
    "",
    html,
    flags=re.DOTALL
)

if removed != 1:

    raise SystemExit(
        "Old login handler not found uniquely. "
        "No changes made."
    )


# ==========================================
# PROFESSIONAL LOGIN ERROR MESSAGES
# ==========================================

alert_css = """
<style>

.mn-login-alert {
    padding: 12px 15px;
    margin-bottom: 15px;
    border-radius: 9px;
    font-size: 13px;
    line-height: 1.6;
    background: rgba(239,68,68,0.08);
    border: 1px solid rgba(239,68,68,0.35);
    color: #f87171;
}

.mn-login-alert.success {
    background: rgba(34,197,94,0.08);
    border-color: rgba(34,197,94,0.35);
    color: #4ade80;
}

.mn-login-alert.warning {
    background: rgba(245,158,11,0.08);
    border-color: rgba(245,158,11,0.35);
    color: #fbbf24;
}

</style>
"""


# ==========================================
# CONNECT CAPTCHA STYLES AND JAVASCRIPT
# ==========================================

if (
    html.count("</head>") != 1
    or html.count("</body>") != 1
):

    raise SystemExit(
        "HTML insertion positions not found."
    )

html = html.replace(
    "</head>",
    captcha_css.group(0)
    + "\n"
    + alert_css
    + "\n</head>",
    1
)

html = html.replace(
    "</body>",
    captcha_js.group(0)
    + "\n</body>",
    1
)


# UPDATE BRAND NAME

html = html.replace(
    "MarketMind AI",
    "MarketNova AI"
)


# ==========================================
# VALIDATE JINJA TEMPLATE
# ==========================================

Environment().parse(html)


# CREATE BACKUP

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

backup = login_path.with_name(
    f"login.html.integration_{timestamp}.bak"
)

shutil.copy2(login_path, backup)


# SAVE UPDATED LOGIN PAGE

login_path.write_text(
    html,
    encoding="utf-8"
)


# ==========================================
# SUCCESS MESSAGE
# ==========================================

print("--------------------------------------")
print("MARKETNOVA AI LOGIN PAGE INTEGRATION")
print("--------------------------------------")
print("Login page backup created")
print("Real login form connected")
print("CSRF protection connected")
print("Email field connected")
print("Password field connected")
print("Browser autofill enabled")
print("CAPTCHA design added")
print("Refresh CAPTCHA connected")
print("Backend error messages connected")
print("Temporary login demonstration removed")
print("Jinja template validated")
print("--------------------------------------")
print("LOGIN PAGE INTEGRATION SUCCESSFUL")
print("--------------------------------------")
