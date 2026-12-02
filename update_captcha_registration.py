
from pathlib import Path
from datetime import datetime
from jinja2 import Environment
import shutil


# ==========================================
# MARKETNOVA AI - CAPTCHA FRONTEND INTEGRATION
# ==========================================

path = Path("templates/register.html")

html = path.read_text(encoding="utf-8")


# PREVENT DUPLICATE INTEGRATION

if 'id="captchaInput"' in html:

    raise SystemExit(
        "CAPTCHA already exists in registration."
    )


# ==========================================
# PROFESSIONAL CAPTCHA CSS
# ==========================================

captcha_css = """
<style>

.mn-captcha-box {
    margin: 22px 0;
    padding: 18px;
    background: #0f172a;
    border: 1px solid #334155;
    border-radius: 14px;
}

.mn-captcha-heading {
    display: flex;
    align-items: center;
    gap: 10px;
    color: #f8fafc;
    font-size: 15px;
    font-weight: 600;
    margin-bottom: 15px;
}

.mn-captcha-heading svg {
    width: 23px;
    height: 23px;
    color: #22d3ee;
    flex-shrink: 0;
}

.mn-captcha-image {
    display: block;
    width: 100%;
    max-width: 300px;
    height: auto;
    margin: 0 auto;
    border-radius: 8px;
    border: 1px solid #475569;
}

.mn-captcha-actions {
    display: flex;
    justify-content: flex-end;
    margin: 12px 0;
}

.mn-captcha-refresh {
    display: flex;
    align-items: center;
    gap: 7px;
    background: transparent;
    border: none;
    color: #22d3ee;
    font-size: 13px;
    cursor: pointer;
    padding: 5px;
}

.mn-captcha-refresh:hover {
    color: #67e8f9;
}

.mn-captcha-refresh svg {
    width: 16px;
    height: 16px;
}

.mn-captcha-label {
    display: block;
    color: #e2e8f0;
    font-size: 13px;
    margin-bottom: 8px;
}

.mn-captcha-input {
    width: 100%;
    box-sizing: border-box;
    padding: 13px 15px;
    background: #0b1220;
    border: 1px solid #334155;
    border-radius: 9px;
    color: #f8fafc;
    font-size: 15px;
    outline: none;
    transition: 0.2s;
}

.mn-captcha-input:focus {
    border-color: #22d3ee;
    box-shadow: 0 0 0 3px rgba(34,211,238,0.12);
}

.mn-captcha-input::placeholder {
    color: #64748b;
}

.mn-captcha-note {
    margin-top: 10px;
    font-size: 12px;
    color: #94a3b8;
}

.mn-captcha-status {
    margin-top: 8px;
    font-size: 12px;
    color: #f87171;
}

</style>
"""


# ==========================================
# CAPTCHA HTML SECTION
# ==========================================

captcha_html = """
<!-- MARKETNOVA AI CAPTCHA SECURITY -->

<div class="mn-captcha-box">

    <div class="mn-captcha-heading">

        <svg viewBox="0 0 24 24"
             fill="none"
             stroke="currentColor"
             stroke-width="2">

            <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11z"/>

            <path d="m9 12 2 2 4-4"/>

        </svg>

        Security Verification

    </div>

    <img
        id="captchaImage"
        class="mn-captcha-image"
        src="{{ url_for('captcha_image') }}"
        data-url="{{ url_for('captcha_image') }}"
        alt="Security CAPTCHA challenge"
        width="300"
        height="85"
    >

    <div class="mn-captcha-actions">

        <button
            type="button"
            id="refreshCaptcha"
            class="mn-captcha-refresh">

            <svg viewBox="0 0 24 24"
                 fill="none"
                 stroke="currentColor"
                 stroke-width="2">

                <path d="M20 11a8 8 0 1 0-2 6"/>

                <path d="M20 4v7h-7"/>

            </svg>

            Refresh CAPTCHA

        </button>

    </div>

    <label
        for="captchaInput"
        class="mn-captcha-label">

        Enter CAPTCHA Code

    </label>

    <input
        type="text"
        id="captchaInput"
        name="captcha"
        class="mn-captcha-input"
        placeholder="Enter the CAPTCHA code"
        maxlength="6"
        minlength="6"
        pattern="[A-Za-z0-9]{6}"
        autocomplete="off"
        autocapitalize="none"
        spellcheck="false"
        required
    >

    <div class="mn-captcha-note">

        Case-sensitive &bull; Valid for 3 minutes

    </div>

    <div
        id="captchaStatus"
        class="mn-captcha-status"
        role="status">
    </div>

</div>

"""


# ==========================================
# CAPTCHA JAVASCRIPT
# ==========================================

captcha_js = """
<script>

(function () {

    const image = document.getElementById("captchaImage");

    const refresh = document.getElementById("refreshCaptcha");

    const input = document.getElementById("captchaInput");

    const status = document.getElementById("captchaStatus");

    image.addEventListener("load", function () {

        refresh.disabled = false;

        status.textContent = "";

    });

    image.addEventListener("error", function () {

        refresh.disabled = false;

        status.textContent =
            "Unable to load CAPTCHA. Please refresh.";

    });

    refresh.addEventListener("click", function () {

        refresh.disabled = true;

        input.value = "";

        status.textContent = "Generating new CAPTCHA...";

        image.src =
            image.dataset.url + "?t=" + Date.now();

    });

    input.addEventListener("input", function () {

        input.value = input.value
            .replace(/[^A-Za-z0-9]/g, "")
            .slice(0, 6);

    });

})();

</script>
"""


# ==========================================
# CHECK INSERTION POSITIONS
# ==========================================

anchor = "<!-- TERMS AND PRIVACY -->"

if html.count(anchor) != 1:

    raise SystemExit(
        "Terms section not found uniquely. "
        "No changes made."
    )

if html.count("</head>") != 1:

    raise SystemExit(
        "HTML head not found uniquely."
    )

if html.count("</body>") != 1:

    raise SystemExit(
        "HTML body not found uniquely."
    )


# ==========================================
# INSERT CAPTCHA COMPONENTS
# ==========================================

html = html.replace(
    "</head>",
    captcha_css + "\n</head>",
    1
)

html = html.replace(
    anchor,
    captcha_html + "\n" + anchor,
    1
)

html = html.replace(
    "</body>",
    captcha_js + "\n</body>",
    1
)


# VALIDATE JINJA TEMPLATE

Environment().parse(html)


# CREATE BACKUP

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

backup = path.with_name(
    f"register.html.captcha_{timestamp}.bak"
)

shutil.copy2(path, backup)


# SAVE UPDATED REGISTRATION PAGE

path.write_text(
    html,
    encoding="utf-8"
)


print("--------------------------------------")
print("MARKETNOVA AI CAPTCHA FRONTEND")
print("--------------------------------------")
print("Registration backup created")
print("Professional CAPTCHA design added")
print("CAPTCHA image connected")
print("Refresh button connected")
print("CAPTCHA input field added")
print("Original registration design preserved")
print("Jinja template validated")
print("--------------------------------------")
print("CAPTCHA FRONTEND INTEGRATION SUCCESSFUL")
print("--------------------------------------")
