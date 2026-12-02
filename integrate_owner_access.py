# MARKETNOVA AI - OWNER ACCESS INTEGRATION

import re
import shutil

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


MARKER = "MARKETNOVA_OWNER_ACCESS_V1"

changes = {}


def replace(source, pattern, replacement):

    result, count = re.subn(
        pattern,
        lambda match: replacement,
        source
    )

    if count != 1:

        raise RuntimeError(
            f"Expected one match, found {count}: {pattern}"
        )

    return result


# ==========================================
# ACCESS CONTROL
# ==========================================

path = Path("access_control.py")

source = path.read_text(encoding="utf-8-sig")

if MARKER in source:

    raise SystemExit(
        "Owner integration already exists."
    )

source = (
    "# " + MARKER + "\n"
    "from owner_access import is_owner_account\n\n"
    + source
)

source = replace(

    source,

    r'def get_effective_plan\(\):',

    '''def get_effective_plan():

    if is_owner_account():

        return "scale"
'''

)

source = replace(

    source,

    r'    return information',

    '''    information["is_owner"] = is_owner_account()

    if information["is_owner"]:

        information["plan_name"] = "Owner"

        information["subscription_mode"] = "owner"

    return information'''

)

changes[path] = source


# ==========================================
# UNLIMITED OWNER USAGE
# ==========================================

path = Path("services/usage_service.py")

source = path.read_text(encoding="utf-8-sig")

source = (
    "from owner_access import is_owner_account\n\n"
    + source
)

source = replace(

    source,

    r'    remaining = max\(\s*0,\s*limit - used\s*\)',

    '''    unlimited = is_owner_account()

    remaining = (
        None if unlimited
        else max(0, limit - used)
    )'''

)

source = replace(

    source,

    r'"limit": limit,',

    '''"limit": None if unlimited else limit,

        "unlimited": unlimited,''',

)

source = replace(

    source,

    r'"limit_reached": used >= limit,',

    '"limit_reached": not unlimited and used >= limit,'

)

source = replace(

    source,

    r'"available": limit > 0,',

    '"available": unlimited or limit > 0,'

)

source = replace(

    source,

    r'and information\["remaining"\] >= amount',

    '''and (
                information.get("unlimited", False)
                or information["remaining"] >= amount
            )'''

)

source = replace(

    source,

    r'        if amount > limit:',

    '''        unlimited = is_owner_account()

        if not unlimited and amount > limit:'''

)

source = replace(

    source,

    r'table\.c\.usage_count\s*<= limit - amount',

    '''True if unlimited else (
                    table.c.usage_count <= limit - amount
                )'''

)

changes[path] = source


# ==========================================
# USAGE DASHBOARD
# ==========================================

path = Path("usage_routes.py")

source = path.read_text(encoding="utf-8-sig")

source = replace(

    source,

    r'            limit = max\(\s*0,\s*int\(data\["limit"\]\)\s*\)',

    '''            unlimited = data.get("unlimited") is True

            limit = (
                0 if unlimited
                else max(0, int(data["limit"]))
            )'''

)

source = replace(

    source,

    r'"limit": limit,',

    '''"limit": limit,

                "unlimited": unlimited,''',

)

source = replace(

    source,

    r'"available": limit > 0,',

    '"available": unlimited or limit > 0,'

)

changes[path] = source


# ==========================================
# OWNER DASHBOARD DISPLAY
# ==========================================

path = Path("templates/usage_limits.html")

source = path.read_text(encoding="utf-8-sig")

source = replace(

    source,

    r"\{% if plan\.plan_name \| lower != 'scale' %\}",

    '''{% if plan.is_owner %}

        <span class="status status-active">
            Developer / Owner Access
        </span>

    {% elif plan.plan_name | lower != 'scale' %}'''

)

source = replace(

    source,

    r'\{% if item\.available %\}',

    '''{% if item.unlimited %}

        <div class="usage-value">
            Unlimited
        </div>

        <p class="remaining">
            {{ item.used }} recorded requests
        </p>

        <p class="description">
            Authorized developer access.
            Security rate limits remain active.
        </p>

    {% elif item.available %}'''

)

changes[path] = source


# ==========================================
# DATASET ANALYZER OWNER DISPLAY
# ==========================================

path = Path(
    "static/js/modules/dataset_analyzer.js"
)

source = path.read_text(encoding="utf-8-sig")

source = replace(

    source,

    r'        const used = Number\(usage\.used\);',

    '''        if (usage.unlimited === true) {

            let panel = $("marketnovaUsagePanel");

            if (!panel) {

                panel = element(
                    "section",
                    null,
                    "insight-card"
                );

                panel.id = "marketnovaUsagePanel";

                $("globalMessage").insertAdjacentElement(
                    "afterend",
                    panel
                );

            }

            panel.replaceChildren(

                element(
                    "h3",
                    "Owner Access - Unlimited Analyses"
                ),

                element(
                    "p",
                    formatNumber(usage.used) +
                    " recorded analyses. No daily quota."
                )

            );

            return;

        }

        const used = Number(usage.used);'''

)

changes[path] = source


# ==========================================
# VALIDATE AND BACK UP
# ==========================================

for path, source in changes.items():

    if path.suffix == ".py":

        compile(source, str(path), "exec")

    elif path.suffix == ".html":

        Environment().parse(source)

    print("[PASS] Validated:", path)


backup_dir = Path("instance/backups") / (

    "owner_integration_" +

    datetime.now().strftime("%Y%m%d_%H%M%S_%f")

)

backup_dir.mkdir(
    parents=True,
    exist_ok=True
)

backups = {}

for path in changes:

    backup = backup_dir / path

    backup.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    shutil.copy2(path, backup)

    backups[path] = backup


try:

    for path, source in changes.items():

        path.write_text(
            source,
            encoding="utf-8"
        )

        print("[PASS] Updated:", path)

    from app import app

    print("[PASS] Application import successful.")

except Exception:

    for path, backup in backups.items():

        shutil.copy2(backup, path)

    print("[ROLLBACK] Original files restored.")

    raise


print("=" * 55)
print("OWNER ACCESS INTEGRATION COMPLETED")
print("=" * 55)

print("http://127.0.0.1:8501/usage-limits")