
from pathlib import Path
from datetime import datetime
from jinja2 import Environment

import ast
import shutil


# ==========================================
# MARKETNOVA AI - SUBSCRIPTION INTEGRATION
# ==========================================

app_path = Path("app.py")

pricing_path = Path("templates/pricing.html")

checkout_path = Path("templates/checkout.html")

routes_path = Path("subscription_routes.py")


# ==========================================
# VERIFY REQUIRED FILES
# ==========================================

required_files = [

    app_path,

    pricing_path,

    checkout_path,

    routes_path

]

for file in required_files:

    if not file.is_file():

        raise SystemExit(
            f"Required file not found: {file}"
        )


# ==========================================
# READ EXISTING CODE
# ==========================================

app_source = app_path.read_text(
    encoding="utf-8"
)

pricing_source = pricing_path.read_text(
    encoding="utf-8"
)

checkout_source = checkout_path.read_text(
    encoding="utf-8"
)

routes_source = routes_path.read_text(
    encoding="utf-8"
)


# ==========================================
# VALIDATE NEW SUBSCRIPTION FILES
# ==========================================

compile(
    routes_source,
    str(routes_path),
    "exec"
)

Environment().parse(checkout_source)

if not checkout_source.strip():

    raise SystemExit(
        "Checkout template is empty."
    )


# ==========================================
# CONNECT FLASK BLUEPRINT
# ==========================================

updated_app = app_source

if "app.register_blueprint(subscription_bp)" not in app_source:

    tree = ast.parse(app_source)

    factory = next(

        (

            node

            for node in tree.body

            if isinstance(node, ast.FunctionDef)

            and node.name == "create_app"

        ),

        None

    )

    if factory is None:

        raise SystemExit(
            "create_app function not found."
        )

    returns = [

        node

        for node in factory.body

        if isinstance(node, ast.Return)

        and isinstance(node.value, ast.Name)

        and node.value.id == "app"

    ]

    if len(returns) != 1:

        raise SystemExit(
            "Unable to integrate safely."
        )

    position = returns[0].lineno - 1

    indent = " " * returns[0].col_offset

    lines = app_source.splitlines(
        keepends=True
    )

    integration = (

        "\n"

        + indent

        + "# MarketNova Subscription System\n"

        + indent

        + "from subscription_routes import subscription_bp\n"

        + indent

        + "app.register_blueprint(subscription_bp)\n\n"

    )

    lines.insert(
        position,
        integration
    )

    updated_app = "".join(lines)


# ==========================================
# CORRECT PRICING PAGE LINKS
# ==========================================

updated_pricing = pricing_source

replacements = {

    '/register?plan=':

        '/checkout?plan=',

    'return "/register?"':

        'return "/checkout?"',

    "return '/register?'":

        "return '/checkout?'"

}

total_changes = 0

for old, new in replacements.items():

    count = updated_pricing.count(old)

    updated_pricing = updated_pricing.replace(
        old,
        new
    )

    total_changes += count


# ==========================================
# VALIDATE UPDATED CODE
# ==========================================

compile(
    updated_app,
    str(app_path),
    "exec"
)

Environment().parse(updated_pricing)

if "/register?plan=" in updated_pricing:

    raise SystemExit(
        "Old subscription links still exist."
    )

if "/checkout?plan=" not in updated_pricing:

    raise SystemExit(
        "Checkout links could not be verified."
    )


# ==========================================
# CREATE SAFE BACKUPS
# ==========================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

app_backup = Path(
    f"app.py.subscription_{timestamp}.bak"
)

pricing_backup = Path(
    f"templates/pricing.html.subscription_{timestamp}.bak"
)

shutil.copy2(
    app_path,
    app_backup
)

shutil.copy2(
    pricing_path,
    pricing_backup
)


# ==========================================
# SAVE UPDATED FILES
# ==========================================

try:

    app_path.write_text(
        updated_app,
        encoding="utf-8"
    )

    pricing_path.write_text(
        updated_pricing,
        encoding="utf-8"
    )

except Exception:

    shutil.copy2(
        app_backup,
        app_path
    )

    shutil.copy2(
        pricing_backup,
        pricing_path
    )

    raise


# ==========================================
# INTEGRATION RESULTS
# ==========================================

print("=" * 55)

print("MARKETNOVA AI - SUBSCRIPTION INTEGRATION")

print("=" * 55)

print("Application Backup: Created")

print("Pricing Backup: Created")

print("Subscription Blueprint: Connected")

print("Checkout Template: Valid")

print("Python Syntax: Valid")

print("Pricing Template: Valid")

print("Subscription Links Updated:", total_changes)

print("Existing Design: Preserved")

print("Integration Completed Successfully")

print("=" * 55)
