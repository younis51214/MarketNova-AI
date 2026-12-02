# ==============================================
# MARKETNOVA AI
# DATASET USAGE FRONTEND INTEGRATION
# Intelligence Beyond Data
# ==============================================

import re
import shutil

from pathlib import Path
from datetime import datetime


JS_FILE = Path(
    "static/js/modules/dataset_analyzer.js"
)

BACKUP_DIR = Path("instance/backups")

MARKER = "MARKETNOVA_SECURE_USAGE_V1"


# ==============================================
# SAFE CODE REPLACEMENT
# ==============================================

def replace_once(source, pattern, replacement, label):

    updated, count = re.subn(
        pattern,
        lambda match: replacement,
        source
    )

    if count != 1:

        raise RuntimeError(
            f"{label}: Expected one match, found {count}."
        )

    print(f"[PASS] {label}")

    return updated


# ==============================================
# FRONTEND INTEGRATION
# ==============================================

def integrate():

    print("=" * 60)
    print("MARKETNOVA AI - SECURE USAGE FRONTEND")
    print("=" * 60)

    if not JS_FILE.is_file():

        raise FileNotFoundError(JS_FILE)

    original = JS_FILE.read_text(
        encoding="utf-8-sig"
    )

    if MARKER in original:

        print("[PASS] Already integrated.")
        return

    updated = original

    # ==========================================
    # SECURE POST ANALYSIS REQUEST
    # ==========================================

    updated = replace_once(

        updated,

        r'async function loadAnalysis\(publicId\)\s*\{'
        r'\s*const result = await request\('
        r'\s*API \+ "/" \+'
        r'\s*encodeURIComponent\(publicId\) \+'
        r'\s*"/analysis"\s*\);',

        '''async function loadAnalysis(publicId) {

        const result = await request(

            API + "/" +
            encodeURIComponent(publicId) +
            "/analysis",

            {
                method: "POST"
            }

        );

        renderUsageInformation(result.usage);''',

        "Secure POST analysis request"

    )

    # ==========================================
    # CSRF TOKEN VERIFICATION
    # ==========================================

    updated = replace_once(

        updated,

        r'headers\.set\(\s*"X-CSRFToken",'
        r'\s*getCSRFToken\(\)\s*\);',

        '''const csrfToken = getCSRFToken();

            if (!csrfToken) {

                throw new Error(
                    "Security token missing. Refresh the page."
                );

            }

            headers.set(
                "X-CSRFToken",
                csrfToken
            );''',

        "CSRF token protection"

    )

    # ==========================================
    # USAGE LIMIT RESPONSE
    # ==========================================

    updated = replace_once(

        updated,

        r'const data = await response\.json\(\);',

        '''const data = await response.json();

        if (
            response.status === 429 &&
            data.error === "USAGE_LIMIT_EXCEEDED"
        ) {

            renderUsageInformation(data.usage);

            throw new Error(
                "Daily analysis limit reached. " +
                "Visit Usage & Limits or upgrade your plan."
            );

        }

        if (
            response.status === 503 &&
            data.error === "USAGE_SERVICE_UNAVAILABLE"
        ) {

            throw new Error(
                "Usage verification is temporarily unavailable. " +
                "Please try again later."
            );

        }''',

        "Usage limit error handling"

    )

    # ==========================================
    # USAGE INFORMATION COMPONENT
    # ==========================================

    usage_component = '''

    // MARKETNOVA_SECURE_USAGE_V1

    function renderUsageInformation(usage) {

        if (!usage || typeof usage !== "object") {
            return;
        }

        const used = Number(usage.used);
        const limit = Number(usage.limit);
        const remaining = Number(usage.remaining);

        if (
            !Number.isFinite(used) ||
            !Number.isFinite(limit) ||
            !Number.isFinite(remaining) ||
            used < 0 ||
            limit < 0 ||
            remaining < 0
        ) {
            return;
        }

        let panel = $("marketnovaUsagePanel");

        if (!panel) {

            panel = element(
                "section",
                null,
                "insight-card"
            );

            panel.id = "marketnovaUsagePanel";

            panel.setAttribute(
                "aria-live",
                "polite"
            );

            const message = $("globalMessage");

            if (!message) {
                return;
            }

            message.insertAdjacentElement(
                "afterend",
                panel
            );

        }

        panel.replaceChildren();

        const exhausted = remaining <= 0;

        panel.appendChild(

            element(
                "h3",
                "Daily Analysis Allowance"
            )

        );

        panel.appendChild(

            element(
                "p",
                formatNumber(used) +
                " / " +
                formatNumber(limit) +
                " analyses used"
            )

        );

        const progress = element("progress");

        progress.max = Math.max(1, limit);

        progress.value = Math.min(
            used,
            progress.max
        );

        progress.style.width = "100%";

        progress.setAttribute(
            "aria-label",
            "Daily analysis usage"
        );

        panel.appendChild(progress);

        panel.appendChild(

            element(
                "p",
                formatNumber(remaining) +
                " analyses remaining today."
            )

        );

        if (typeof usage.reset_at === "string") {

            const resetDate = new Date(
                usage.reset_at
            );

            if (!Number.isNaN(resetDate.getTime())) {

                panel.appendChild(

                    element(
                        "p",
                        "Next reset: " +
                        resetDate.toLocaleString()
                    )

                );

            }

        }

        if (exhausted) {

            panel.appendChild(

                element(
                    "p",
                    "Daily limit reached. Upgrade your plan " +
                    "or wait for the next reset."
                )

            );

        }

        const links = element("div");

        links.style.display = "flex";
        links.style.gap = "16px";
        links.style.flexWrap = "wrap";

        const usageLink = element(
            "a",
            "View Usage & Limits"
        );

        usageLink.href = "/usage-limits";

        links.appendChild(usageLink);

        const upgradeLink = element(
            "a",
            "View Subscription Plans"
        );

        upgradeLink.href = "/pricing";

        links.appendChild(upgradeLink);

        panel.appendChild(links);

    }

'''

    updated = replace_once(

        updated,

        r'    async function loadAnalysis\(publicId\)',

        usage_component +
        "    async function loadAnalysis(publicId)",

        "Usage counter and upgrade navigation"

    )

    # ==========================================
    # PRESERVE PREVIOUS ANALYSIS STATE
    # ==========================================

    updated = replace_once(

        updated,

        r'state\.activeDataset = result\.dataset;'
        r'\s*setText\(',

        'setText(',

        "Preserve active dataset until analysis succeeds"

    )

    # ==========================================
    # HANDLE UPLOAD SUCCESS SEPARATELY
    # ==========================================

    updated = replace_once(

        updated,

        r'await loadAnalysis\('
        r'\s*result\.dataset\.public_id\s*\);'
        r'\s*showMessage\('
        r'\s*"Dataset uploaded and analyzed successfully\."\s*\);'
        r'\s*await loadHistory\(\);',

        '''try {

                await loadAnalysis(
                    result.dataset.public_id
                );

                await loadHistory();

                showMessage(
                    "Dataset uploaded and analyzed successfully."
                );

            } catch (analysisError) {

                await loadHistory();

                showMessage(
                    "Dataset uploaded successfully. " +
                    "Analysis not completed: " +
                    analysisError.message,
                    "warning"
                );

            }''',

        "Preserve uploaded dataset when analysis fails"

    )

    # ==========================================
    # IMPROVE HISTORY BUTTON LABEL
    # ==========================================

    updated = replace_once(

        updated,

        r'const openButton = element\('
        r'\s*"button",\s*"Open"\s*\);',

        '''const openButton = element(
                    "button",
                    "Analyze"
                );

                openButton.title =
                    "Run analysis using one daily analysis allowance";''',

        "Clarify history analysis usage"

    )

    # ==========================================
    # FIX TEXT ENCODING
    # ==========================================

    updated = updated.replace(
        "â€”",
        "\\u2014"
    )

    updated = updated.replace(
        "Â·",
        "\\u00B7"
    )

    # ==========================================
    # CREATE AUTOMATIC BACKUP
    # ==========================================

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = BACKUP_DIR / (
        f"dataset_analyzer_before_usage_{timestamp}.js"
    )

    shutil.copy2(
        JS_FILE,
        backup
    )

    print(f"[PASS] Backup created: {backup}")

    # ==========================================
    # SAVE UPDATED JAVASCRIPT
    # ==========================================

    try:

        JS_FILE.write_text(
            updated,
            encoding="utf-8"
        )

        saved = JS_FILE.read_text(
            encoding="utf-8"
        )

        if MARKER not in saved:

            raise RuntimeError(
                "Usage integration marker missing."
            )

        if saved != updated:

            raise RuntimeError(
                "File verification failed."
            )

    except Exception:

        shutil.copy2(
            backup,
            JS_FILE
        )

        print("[ROLLBACK] Original JavaScript restored.")

        raise

    print("[PASS] Updated JavaScript saved")

    print("=" * 60)
    print("FRONTEND USAGE INTEGRATION COMPLETED")
    print("=" * 60)

    print("Dataset Analyzer:")
    print("http://127.0.0.1:8501/dataset-analyzer")

    print("Usage Dashboard:")
    print("http://127.0.0.1:8501/usage-limits")


if __name__ == "__main__":

    integrate()