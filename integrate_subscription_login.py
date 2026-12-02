from pathlib import Path
from datetime import datetime
import ast
import shutil

APP_FILE = Path("app.py")

source = APP_FILE.read_text(encoding="utf-8")

tree = ast.parse(source)

login_functions = [
    node for node in ast.walk(tree)
    if isinstance(node, ast.FunctionDef)
    and node.name == "login"
]

if len(login_functions) != 1:
    raise RuntimeError("Login function not found safely.")

login_node = login_functions[0]

lines = source.splitlines(keepends=True)

start = login_node.lineno - 1
end = login_node.end_lineno

login_code = "".join(lines[start:end])

if "SUBSCRIPTION LOGIN RESTORATION" in login_code:
    print("Subscription login already integrated.")
    raise SystemExit(0)

old_session = (
    "            session.clear()\n"
    "\n"
    "            logged_in = login_user("
)

new_session = (
    "            # SUBSCRIPTION LOGIN RESTORATION\n"
    "            pending_subscription = session.get("
    "'pending_subscription')\n"
    "\n"
    "            session.clear()\n"
    "\n"
    "            logged_in = login_user("
)

if login_code.count(old_session) != 1:
    raise RuntimeError(
        "Secure login session block not found."
    )

login_code = login_code.replace(
    old_session,
    new_session,
    1
)

old_redirect = (
    "            return redirect(\n"
    '                url_for("dashboard")\n'
    "            )"
)

new_redirect = '''
            # RESTORE SELECTED SUBSCRIPTION

            if isinstance(pending_subscription, dict):

                from subscription_routes import validate_plan

                selected_plan = pending_subscription.get(
                    "plan", ""
                )

                selected_billing = pending_subscription.get(
                    "billing", ""
                )

                if (
                    isinstance(selected_plan, str)
                    and isinstance(selected_billing, str)
                    and validate_plan(
                        selected_plan,
                        selected_billing
                    )
                ):

                    return redirect(
                        url_for(
                            "subscription.checkout",
                            plan=selected_plan,
                            billing=selected_billing
                        )
                    )

            return redirect(
                url_for("dashboard")
            )'''.lstrip("\n")

if login_code.count(old_redirect) != 1:
    raise RuntimeError(
        "Dashboard redirect block not found safely."
    )

login_code = login_code.replace(
    old_redirect,
    new_redirect,
    1
)

updated_source = (
    "".join(lines[:start])
    + login_code
    + "".join(lines[end:])
)

compile(updated_source, "app.py", "exec")

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

backup = Path(
    f"app.py.subscription_login_{timestamp}.bak"
)

shutil.copy2(APP_FILE, backup)

APP_FILE.write_text(
    updated_source,
    encoding="utf-8"
)

print("=" * 55)
print("MARKETNOVA AI - SUBSCRIPTION LOGIN")
print("=" * 55)
print("Application Backup: Created")
print("Python Syntax: Valid")
print("Selected Plan Restoration: Connected")
print("Billing Restoration: Connected")
print("Server-side Plan Validation: Enabled")
print("Existing Login Security: Preserved")
print("Integration Completed Successfully")
print("=" * 55)