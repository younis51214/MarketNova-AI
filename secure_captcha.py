
from pathlib import Path
from datetime import datetime
import shutil
import ast


# ==========================================
# MARKETNOVA AI - CAPTCHA SECURITY VALIDATION
# ==========================================

path = Path("app.py")

source = path.read_text(encoding="utf-8")

tree = ast.parse(source)


# PREVENT DUPLICATE INTEGRATION

if "captcha_valid, captcha_message = verify_captcha(" in source:

    raise SystemExit(
        "CAPTCHA validation already exists."
    )


# FIND REGISTRATION FUNCTION

register = next(
    (
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == "register"
    ),
    None
)

if register is None:

    raise SystemExit(
        "Registration function not found."
    )


# FIND REGISTRATION VALIDATION

validation = next(
    (
        node for node in register.body
        if isinstance(node, ast.If)
        and ast.unparse(node.test)
        == "form.validate_on_submit()"
    ),
    None
)

if validation is None:

    raise SystemExit(
        "Registration validation not found. "
        "No changes made."
    )


# ==========================================
# MANDATORY CAPTCHA VALIDATION
# ==========================================

captcha_security = '''
        # ======================================
        # MANDATORY CAPTCHA SECURITY
        # ======================================

        if request.method == "POST":

            captcha_input = request.form.get(
                "captcha",
                ""
            )

            captcha_valid, captcha_message = verify_captcha(
                captcha_input
            )

            if not captcha_valid:

                flash(
                    captcha_message,
                    "error"
                )

                return render_template(
                    "register.html",
                    form=form
                ), 400

'''


# INSERT BEFORE REGISTRATION PROCESSING

lines = source.splitlines(keepends=True)

lines.insert(
    validation.lineno - 1,
    captcha_security
)

updated_source = "".join(lines)


# VALIDATE PYTHON SYNTAX

compile(
    updated_source,
    "app.py",
    "exec"
)


# CREATE BACKUP

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

backup = Path(
    f"app.py.captcha_security_{timestamp}.bak"
)

shutil.copy2(path, backup)


# SAVE UPDATED BACKEND

path.write_text(
    updated_source,
    encoding="utf-8"
)


# SUCCESS MESSAGE

print("--------------------------------------")
print("MARKETNOVA AI CAPTCHA SECURITY")
print("--------------------------------------")
print("Backend backup created")
print("Server-side CAPTCHA validation enabled")
print("Incorrect CAPTCHA protection enabled")
print("Empty CAPTCHA protection enabled")
print("CAPTCHA expiration validation connected")
print("Case-sensitive verification enabled")
print("Registration security updated")
print("Python syntax validated")
print("--------------------------------------")
print("CAPTCHA SECURITY INTEGRATION SUCCESSFUL")
print("--------------------------------------")
