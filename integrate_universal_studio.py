
import re
import shutil
import subprocess
import sys

from pathlib import Path
from datetime import datetime


ROOT = Path(__file__).resolve().parent

ROUTES = ROOT / "product_studio_routes.py"

TEMPLATE = (
    ROOT / "templates/modules/product_studio.html"
)

JAVASCRIPT = (
    ROOT / "static/js/studio/product_studio.js"
)

FILES = [ROUTES, TEMPLATE, JAVASCRIPT]

MARKER = "MARKETNOVA_UNIVERSAL_STUDIO_V2"


for file in FILES:

    if not file.is_file():

        raise SystemExit(
            f"Required file missing: {file.name}"
        )


originals = {
    file: file.read_text(encoding="utf-8")
    for file in FILES
}


if any(
    MARKER in content
    for content in originals.values()
):

    raise SystemExit(
        "Integration marker already exists. "
        "Do not run the integration twice."
    )


routes = originals[ROUTES]

template = originals[TEMPLATE]

javascript = originals[JAVASCRIPT]


# ==========================================
# UNIVERSAL BACKEND API
# ==========================================

routes += '''

# MARKETNOVA_UNIVERSAL_STUDIO_V2

from services.universal_product_engine import (
    UniversalProductEngine
)


@product_studio_bp.post(
    "/api/product-studio/universal-generate"
)
@login_required
@limiter.limit("3 per minute")
def universal_generate():

    if not is_verified_account():

        return jsonify({
            "success": False,
            "message": "Verified account required."
        }), 403

    if not can_access_feature("content"):

        return jsonify({
            "success": False,
            "message": "Feature access required."
        }), 403

    if not request.is_json:

        return jsonify({
            "success": False,
            "message": "JSON request required."
        }), 415

    if request.content_length is None:

        return jsonify({
            "success": False,
            "message": "Content length required."
        }), 411

    if request.content_length > 8192:

        return jsonify({
            "success": False,
            "message": "Request is too large."
        }), 413

    payload = request.get_json(silent=True)

    try:

        validated = (
            UniversalProductEngine.validate_input(
                payload
            )
        )

        UniversalProductEngine.get_configuration()

    except ValueError:

        return jsonify({
            "success": False,
            "message": "Invalid product information."
        }), 400

    except RuntimeError:

        return jsonify({
            "success": False,
            "message": "AI service is not configured."
        }), 503

    allowed, message = consume_usage(
        "monthly_ai_requests",
        amount=1
    )

    if not allowed:

        status = (
            429 if message == "Usage limit exceeded."
            else 403 if message ==
            "Resource unavailable on your plan."
            else 503
        )

        return jsonify({
            "success": False,
            "message": message
        }), status

    try:

        result = UniversalProductEngine.analyze(
            validated
        )

        return jsonify(result)

    except Exception as exc:

        code = getattr(exc, "code", None)

        if code == 429:

            return jsonify({
                "success": False,
                "message": (
                    "AI provider quota reached. "
                    "Please try again later."
                )
            }), 429

        current_app.logger.warning(
            "Universal product generation failed: %s",
            type(exc).__name__
        )

        return jsonify({
            "success": False,
            "message": (
                "AI design generation failed. "
                "Please try again later."
            )
        }), 502

'''


# ==========================================
# UNIVERSAL PRODUCT INPUT
# ==========================================

category_pattern = r"""<select\b(?=[^>]*\bid=["']category["'])[^>]*>.*?</select>"""

template, count = re.subn(

    category_pattern,

    '''
    <input
        type="text"
        id="category"
        name="category"
        value="Automatic AI Detection"
        readonly
    >
    ''',

    template,

    count=1,

    flags=re.DOTALL | re.IGNORECASE

)

if count != 1:

    raise SystemExit(
        "Category selector not found. "
        "No files changed."
    )


template = template.replace(

    "</head>",

    """
    <!-- MARKETNOVA_UNIVERSAL_STUDIO_V2 -->
    </head>
    """,

    1

)


# ==========================================
# FRONTEND AI GEOMETRY INTEGRATION
# ==========================================

javascript = '''

/* MARKETNOVA_UNIVERSAL_STUDIO_V2 */

import {
    buildUniversalModel
} from "./universal_geometry.js";

''' + javascript


# Preserve the original procedural renderer.

pattern = r'function\s+buildModel\s*\(\s*result\s*\)'

javascript, count = re.subn(

    pattern,

    "function buildLegacyModel(result)",

    javascript,

    count=1

)

if count != 1:

    raise SystemExit(
        "Existing renderer not found. "
        "No files changed."
    )


javascript += '''

function buildModel(result) {

    if (
        result.generation_method !== "ai_procedural"
    ) {

        return buildLegacyModel(result);

    }

    const newModel = buildUniversalModel(result);

    if (model) {

        scene.remove(model);

        disposeModel(model);

    }

    model = newModel;

    scene.add(model);

    modelSize = 3;

    currentDesign = result;

    $("viewerPlaceholder").hidden = true;

    $("downloadPNG").disabled = false;

    $("downloadGLB").disabled = false;

    $("viewerStatus").textContent =
        "AI Concept Model Ready";

    setView("perspective");

    const details = $("designDetails");

    details.replaceChildren();

    const fields = [

        ["Product", result.product.product],

        ["Business", result.product.business],

        ["Detected category", result.design.category],

        ["Components", result.component_count],

        ["Generation", "Gemini AI-assisted geometry"],

        ["Design summary", result.design.summary],

        [
            "Accuracy",
            "Conceptual model, not engineering CAD"
        ]

    ];

    for (const [label, value] of fields) {

        const row = document.createElement("div");

        const heading = document.createElement("strong");

        heading.textContent = label + ": ";

        const content = document.createElement("span");

        content.textContent = String(value ?? "");

        row.append(heading, content);

        details.append(row);

    }

}

'''


old_endpoint = "/api/product-studio/generate"

new_endpoint = "/api/product-studio/universal-generate"

if old_endpoint not in javascript:

    raise SystemExit(
        "Existing generation endpoint not found. "
        "No files changed."
    )

javascript = javascript.replace(
    old_endpoint,
    new_endpoint
)


# Allow sufficient time for the AI provider.

javascript = javascript.replace(
    "AbortSignal.timeout(30000)",
    "AbortSignal.timeout(90000)"
)


# Disable fixed category defaults.

defaults_pattern = (
    r'function\s+applyCategoryDefaults'
    r'\s*\(\s*\)\s*\{'
)

javascript, count = re.subn(

    defaults_pattern,

    """
    function applyCategoryDefaults() {

        return;

    }

    function applyLegacyCategoryDefaults() {
    """,

    javascript,

    count=1

)

if count != 1:

    raise SystemExit(
        "Category defaults function not found. "
        "No files changed."
    )


# ==========================================
# BACKUP AND VERIFICATION
# ==========================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup = (
    ROOT / "instance/backups"
    / f"universal_studio_{timestamp}"
)

backup.mkdir(
    parents=True,
    exist_ok=False
)


for file in FILES:

    destination = backup / file.relative_to(ROOT)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    shutil.copy2(file, destination)


try:

    compile(
        routes,
        str(ROUTES),
        "exec"
    )

    subprocess.run(

        [
            "node",
            "--input-type=module",
            "--check"
        ],

        input=javascript,

        text=True,

        check=True

    )

    ROUTES.write_text(
        routes,
        encoding="utf-8"
    )

    TEMPLATE.write_text(
        template,
        encoding="utf-8"
    )

    JAVASCRIPT.write_text(
        javascript,
        encoding="utf-8"
    )

    subprocess.run(

        [
            sys.executable,
            "-m",
            "py_compile",
            str(ROUTES)
        ],

        check=True

    )

    print("=" * 55)

    print("UNIVERSAL STUDIO INTEGRATION SUCCESSFUL")

    print("Python syntax: PASSED")

    print("JavaScript syntax: PASSED")

    print("Universal AI endpoint: ADDED")

    print("Automatic category detection: CONNECTED")

    print("Dynamic geometry renderer: CONNECTED")

    print("Backup:", backup)

    print("=" * 55)

except Exception as error:

    for file in FILES:

        file.write_text(
            originals[file],
            encoding="utf-8"
        )

    print("Integration failed.")

    print("Original files restored.")

    print("Error:", type(error).__name__)

    raise SystemExit(1)
