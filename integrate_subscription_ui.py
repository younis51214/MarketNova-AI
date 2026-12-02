# MARKETNOVA AI
# SUBSCRIPTION MANAGEMENT UI INTEGRATION

import re
import shutil

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


path = Path("templates/subscription.html")

source = path.read_text(encoding="utf-8-sig")

marker = "MARKETNOVA_SUBSCRIPTION_UI_V1"

if marker in source:
    raise SystemExit("Subscription UI already integrated.")


assets = [

    Path("static/css/modules/subscription_management.css"),

    Path("static/js/modules/subscription_management.js")

]

for asset in assets:

    if not asset.is_file() or asset.stat().st_size == 0:

        raise RuntimeError(f"Missing asset: {asset}")


stylesheet = '''
<link rel="stylesheet"
      href="{{ url_for('static',
      filename='css/modules/subscription_management.css') }}">
'''


controls = '''
<!-- MARKETNOVA_SUBSCRIPTION_UI_V1 -->

{% if is_owner_profile|default(false) %}

<section class="mn-subscription-controls">

    <h2>Owner Access</h2>

    <p class="mn-subscription-description">
        Your developer account does not require
        subscription payments.
    </p>

    <a class="mn-subscription-button"
       href="/usage-limits">
        View Usage & Permissions
    </a>

</section>

{% else %}

<section class="mn-subscription-controls"
         id="mnSubscriptionControls"
         data-plan="{{ effective_plan|default('free', true) }}"
         data-csrf="{{ csrf_token() }}">

    <h2>Manage Your Subscription</h2>

    <p class="mn-subscription-description">
        Manage your billing cycle, renew your plan,
        schedule changes and review subscription history.
        All payments are currently simulated.
    </p>

    <div class="mn-subscription-actions">

        <article class="mn-subscription-action">

            <h3>Renew Plan</h3>

            <p>Extend your existing paid subscription.</p>

            <label for="mnRenewalBilling">
                Billing cycle
            </label>

            <select id="mnRenewalBilling"
                    class="mn-subscription-select">

                <option value="monthly">Monthly</option>

                <option value="yearly">Yearly</option>

            </select>

            <button type="button"
                    id="mnRenewButton"
                    class="mn-subscription-button"
                    disabled>
                Renew Plan
            </button>

        </article>


        <article class="mn-subscription-action">

            <h3>Upgrade Plan</h3>

            <p>
                Unlock more intelligence tools
                and higher usage limits.
            </p>

            <a href="/pricing"
               class="mn-subscription-button">
                Compare Plans
            </a>

        </article>


        <article class="mn-subscription-action">

            <h3>Downgrade Plan</h3>

            <p>
                Schedule a lower plan for the end
                of your current billing period.
                Paid plans require a separate payment.
            </p>

            <label for="mnDowngradePlan">
                Target plan
            </label>

            <select id="mnDowngradePlan"
                    class="mn-subscription-select">
            </select>

            <button type="button"
                    id="mnDowngradeButton"
                    class="mn-subscription-button"
                    disabled>
                Schedule Downgrade
            </button>

        </article>


        <article class="mn-subscription-action">

            <h3>Cancel Subscription</h3>

            <p>
                Keep your paid access until expiry.
                Your existing datasets will not be deleted.
            </p>

            <button type="button"
                    id="mnCancelButton"
                    class="mn-subscription-button danger"
                    disabled>
                Cancel Subscription
            </button>

        </article>

    </div>


    <div id="mnSubscriptionNotice"
         class="mn-subscription-notice"
         role="status"
         aria-live="polite">

        Checking subscription status...

    </div>


    <button type="button"
            id="mnReverseButton"
            class="mn-subscription-button"
            style="margin-top:16px"
            hidden
            disabled>

        Reverse Scheduled Change

    </button>


    <section class="mn-subscription-history">

        <h3>Scheduled Change History</h3>

        <table>

            <thead>

                <tr>

                    <th>Change</th>

                    <th>Target Plan</th>

                    <th>Status</th>

                    <th>Effective Date</th>

                </tr>

            </thead>

            <tbody id="mnSubscriptionHistoryBody">

                <tr>

                    <td colspan="4">
                        Loading history...
                    </td>

                </tr>

            </tbody>

        </table>

    </section>

</section>

<script defer
        src="{{ url_for('static',
        filename='js/modules/subscription_management.js') }}">
</script>

{% endif %}
'''


# Preserve existing page design.

updated, count = re.subn(

    r"</head\s*>",

    lambda match: stylesheet + "\n" + match.group(),

    source,

    flags=re.IGNORECASE

)

if count != 1:

    raise RuntimeError("Template head not recognized.")


updated, count = re.subn(

    r"</main\s*>",

    lambda match: controls + "\n" + match.group(),

    updated,

    flags=re.IGNORECASE

)

if count != 1:

    raise RuntimeError("Template main section not recognized.")


# Validate template syntax.

Environment().parse(updated)

print("[PASS] HTML template validated.")


# Backup original template.

backup = Path("instance/backups") / (

    "subscription_ui_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")

)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(path, backup / path.name)

print("[PASS] Original template backed up.")


try:

    path.write_text(updated, encoding="utf-8")

    from app import app

    app.jinja_env.get_template("subscription.html")

    routes = {

        (rule.rule, method)

        for rule in app.url_map.iter_rules()

        for method in rule.methods

    }

    required = {

        ("/my-subscription", "GET"),

        ("/checkout", "GET"),

        ("/api/subscriptions/pending-change", "GET"),

        ("/api/subscriptions/change-history", "GET"),

        ("/api/subscriptions/downgrade", "POST"),

        ("/api/subscriptions/downgrade/cancel", "POST"),

        ("/api/subscriptions/cancel", "POST"),

        ("/api/subscriptions/cancel/reverse", "POST")

    }

    if not required.issubset(routes):

        raise RuntimeError("Required API routes missing.")


    print("[PASS] Subscription routes verified.")

    print("[PASS] CSS and JavaScript connected.")

    print("[PASS] Management controls integrated.")

except Exception:

    shutil.copy2(backup / path.name, path)

    print("[ROLLBACK] Original template restored.")

    raise


print("=" * 50)

print("SUBSCRIPTION MANAGEMENT UI INTEGRATED")

print("=" * 50)