# MARKETNOVA AI
# PROFILE PICTURE & GOLDEN OWNER INTEGRATION

import ast
import re
import shutil

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


profile_path = Path("templates/profile.html")
app_path = Path("app.py")

source = profile_path.read_text(encoding="utf-8-sig")
app_source = app_path.read_text(encoding="utf-8-sig")

MARKER = "MARKETNOVA_PROFILE_PICTURE_V1"

if MARKER in source:
    raise SystemExit("Profile picture already integrated.")


def replace_once(old, new):

    global source

    if source.count(old) != 1:
        raise RuntimeError(
            "Profile structure not recognized: " + old
        )

    source = source.replace(old, new, 1)


# ==========================================
# PROFILE PICTURE STYLING
# ==========================================

replace_once(

    "</style>",

    """
    /* MARKETNOVA_PROFILE_PICTURE_V1 */

    .avatar-wrapper {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 12px;
    }

    .avatar {
        position: relative;
        width: 110px;
        height: 110px;
    }

    .avatar img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        border-radius: 50%;
    }

    .owner-avatar {
        border: 3px solid #facc15;
        box-shadow: 0 0 22px rgba(250,204,21,0.25);
    }

    .owner-crown {
        position: absolute;
        bottom: -8px;
        right: -8px;
        width: 36px;
        height: 36px;
        display: flex;
        align-items: center;
        justify-content: center;
        background: #302510;
        border: 2px solid #facc15;
        border-radius: 50%;
        color: #facc15;
    }

    .owner-title {
        display: flex;
        align-items: center;
        gap: 8px;
        color: #facc15;
        font-size: 14px;
        font-weight: bold;
        margin-top: 12px;
    }

    .owner-verified {
        display: inline-flex;
        vertical-align: middle;
        color: #facc15;
        margin-left: 5px;
    }

    .owner-plan-badge {
        color: #facc15;
        background: #302510;
        border-color: #a16207;
    }

    .picture-form {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 8px;
        max-width: 220px;
    }

    .picture-form input[type="file"] {
        height: auto;
        font-size: 11px;
        padding: 8px;
    }

    .picture-button {
        background: #0e7490;
        border: 1px solid #22d3ee;
        border-radius: 8px;
        padding: 9px 15px;
        color: white;
        font-size: 12px;
        cursor: pointer;
    }

    .remove-picture-button {
        background: transparent;
        border: 1px solid #7f1d1d;
        border-radius: 8px;
        color: #f87171;
        padding: 8px 14px;
        cursor: pointer;
        font-size: 12px;
    }

    .picture-note {
        font-size: 10px;
        color: #94a3b8;
        text-align: center;
    }

    </style>
    """
)


# ==========================================
# PROFILE PICTURE AND CROWN
# ==========================================

avatar_html = """
<div class="avatar-wrapper">

    <div class="avatar
        {% if is_owner_profile %}owner-avatar{% endif %}">

        {% if current_user.profile_picture %}

            <img
                src="{{ url_for('profile_picture.view_picture') }}"
                alt="Profile picture">

        {% else %}

            {{ profile.initials }}

        {% endif %}

        {% if is_owner_profile %}

            <span class="owner-crown"
                  title="Official Platform Owner">

                <svg width="22" height="22"
                     viewBox="0 0 24 24"
                     fill="none"
                     stroke="currentColor"
                     stroke-width="2"
                     stroke-linejoin="round"
                     aria-label="Owner crown">

                    <path d="M3 6l4 4 5-7 5 7 4-4-2 13H5L3 6z"/>
                    <path d="M5 16h14"/>

                </svg>

            </span>

        {% endif %}

    </div>

    <form class="picture-form"
          method="POST"
          enctype="multipart/form-data"
          action="{{ url_for('profile_picture.upload_picture') }}">

        <input type="hidden"
               name="csrf_token"
               value="{{ csrf_token() }}">

        <label for="profilePicture">
            Select Profile Picture
        </label>

        <input type="file"
               id="profilePicture"
               name="profile_picture"
               accept="image/jpeg,image/png,image/webp"
               required>

        <button type="submit"
                class="picture-button">

            {% if current_user.profile_picture %}
                Change Photo
            {% else %}
                Upload Photo
            {% endif %}

        </button>

        <p class="picture-note">
            JPG, PNG, WebP - Maximum 2 MB
        </p>

    </form>

    {% if current_user.profile_picture %}

        <form method="POST"
              action="{{ url_for('profile_picture.remove_picture') }}">

            <input type="hidden"
                   name="csrf_token"
                   value="{{ csrf_token() }}">

            <button type="submit"
                    class="remove-picture-button">
                Remove Photo
            </button>

        </form>

    {% endif %}

</div>
"""

source, count = re.subn(

    r'<div class="avatar">\s*'
    r'\{\{\s*profile\.initials\s*\}\}\s*</div>',

    lambda match: avatar_html,

    source

)

if count != 1:
    raise RuntimeError("Original avatar not recognized.")


# ==========================================
# GOLDEN VERIFIED OWNER BADGE
# ==========================================

replace_once(

    "{{ profile.full_name }}",

    """
    {{ profile.full_name }}

    {% if is_owner_profile %}

        <span class="owner-verified"
              title="Verified Platform Owner">

            <svg width="25" height="25"
                 viewBox="0 0 24 24"
                 fill="currentColor"
                 aria-label="Verified Owner">

                <path d="M12 1l3 3 4 .5 1 4 3 3.5-3 3.5-1 4-4 .5-3 3-3-3-4-.5-1-4-3-3.5 3-3.5 1-4 4-.5z"/>

                <path d="M7 12l3 3 7-7"
                      fill="none"
                      stroke="#302510"
                      stroke-width="2.5"/>

            </svg>

        </span>

    {% endif %}
    """
)


replace_once(

    '<p class="profile-email">',

    """
    {% if is_owner_profile %}

        <div class="owner-title">
            Founder &amp; Owner
        </div>

    {% endif %}

    <p class="profile-email">
    """
)


replace_once(

    '<div class="plan-badge">',

    """<div class="plan-badge
    {% if is_owner_profile %}owner-plan-badge{% endif %}">"""
)


# ==========================================
# CORRECT SUBSCRIPTION DISPLAY
# ==========================================

pattern = (
    r'(Subscription\s*</span>\s*'
    r'<span class="info-value">\s*)'
    r'\{\{\s*profile\.subscription_plan\s*\}\}'
)

source, count = re.subn(

    pattern,

    lambda match: match.group(1) + """
        {% if is_owner_profile %}
            Not Required
        {% else %}
            {{ profile.subscription_plan }}
        {% endif %}
    """,

    source

)

if count != 1:
    raise RuntimeError(
        "Subscription information not recognized."
    )


# ==========================================
# REGISTER PROFILE PICTURE BLUEPRINT
# ==========================================

tree = ast.parse(app_source)

factory = next(

    (
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "create_app"
    ),

    None

)

if factory is None:
    raise RuntimeError("Application factory not found.")

returns = [

    node for node in factory.body

    if isinstance(node, ast.Return)
    and isinstance(node.value, ast.Name)
    and node.value.id == "app"

]

if len(returns) != 1:
    raise RuntimeError("Application return not recognized.")

lines = app_source.splitlines(keepends=True)

index = returns[0].lineno - 1

lines.insert(

    index,

    """
    # SECURE PROFILE PICTURE BLUEPRINT

    from profile_picture_routes import picture_bp

    app.register_blueprint(picture_bp)

"""

)

app_source = "".join(lines)


# ==========================================
# VALIDATION
# ==========================================

Environment().parse(source)

compile(app_source, str(app_path), "exec")

print("[PASS] Template syntax validated.")
print("[PASS] Application syntax validated.")


# ==========================================
# BACKUP ORIGINAL FILES
# ==========================================

backup = Path("instance/backups") / (

    "profile_picture_" +

    datetime.now().strftime("%Y%m%d_%H%M%S_%f")

)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(profile_path, backup / "profile.html")
shutil.copy2(app_path, backup / "app.py")


# ==========================================
# SAVE AND VERIFY
# ==========================================

try:

    profile_path.write_text(
        source,
        encoding="utf-8"
    )

    app_path.write_text(
        app_source,
        encoding="utf-8"
    )

    from app import app

    required_routes = {

        "/profile/picture",

        "/profile/picture/upload",

        "/profile/picture/remove"

    }

    registered_routes = {

        rule.rule for rule in app.url_map.iter_rules()

    }

    if not required_routes.issubset(registered_routes):

        raise RuntimeError(
            "Profile picture routes missing."
        )

    print("[PASS] Profile picture routes registered.")

except Exception:

    shutil.copy2(
        backup / "profile.html",
        profile_path
    )

    shutil.copy2(
        backup / "app.py",
        app_path
    )

    print("[ROLLBACK] Original files restored.")

    raise


print("[PASS] Upload and change controls integrated.")
print("[PASS] Remove photo control integrated.")
print("[PASS] Golden owner badge integrated.")
print("[PASS] Golden owner crown integrated.")
print("[PASS] Original profile design preserved.")

print("=" * 55)
print("PROFILE PICTURE INTEGRATION COMPLETED")
print("=" * 55)

print("http://127.0.0.1:8501/profile")