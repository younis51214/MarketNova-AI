# ==============================================
# MARKETNOVA AI
# DYNAMIC FRONTEND STORAGE INTEGRATION
# Intelligence Beyond Data
# ==============================================

import re
import shutil
import subprocess

from pathlib import Path
from datetime import datetime


JS_FILE = Path(
    "static/js/modules/dataset_analyzer.js"
)

SERVICE_FILE = Path(
    "services/dataset_service.py"
)

BACKUP_DIR = Path("instance/backups")

MARKER = "MARKETNOVA_DYNAMIC_FRONTEND_STORAGE_V1"


def replace_once(source, pattern, replacement, label):

    updated, count = re.subn(
        pattern,
        lambda match: replacement,
        source
    )

    if count != 1:

        raise RuntimeError(
            f"{label}: Expected 1 match, found {count}."
        )

    print(f"[PASS] {label}")

    return updated


def integrate():

    print("=" * 60)
    print("MARKETNOVA AI - DYNAMIC STORAGE FRONTEND")
    print("=" * 60)

    service = SERVICE_FILE.read_text(
        encoding="utf-8-sig"
    )

    if "MARKETNOVA_DYNAMIC_STORAGE_V1" not in service:

        raise RuntimeError(
            "Complete backend storage integration first."
        )

    print("[PASS] Backend storage integration found")

    original = JS_FILE.read_text(
        encoding="utf-8-sig"
    )

    if MARKER in original:

        print("[PASS] Already integrated.")
        return

    if "MARKETNOVA_SECURE_USAGE_V1" not in original:

        raise RuntimeError(
            "Previous usage integration is missing."
        )

    updated = original

    # ==========================================
    # DYNAMIC STORAGE STATE
    # ==========================================

    updated = replace_once(

        updated,

        r'busy:\s*false',

        '''busy: false,
        storage: null''',

        "Dynamic storage state"

    )

    # ==========================================
    # UPLOAD BUTTON SECURITY
    # ==========================================

    updated = replace_once(

        updated,

        r'active \|\| !state\.selectedFile;',

        '''active ||
            !state.selectedFile ||
            !canUploadDataset();''',

        "Upload button state"

    )

    updated = replace_once(

        updated,

        r'\$\("uploadButton"\)\.disabled = false;',

        '''$("uploadButton").disabled =
                !canUploadDataset();''',

        "Subscription-based upload button"

    )

    # ==========================================
    # STORAGE PERMISSION HELPER
    # ==========================================

    helper = '''

    // MARKETNOVA_DYNAMIC_FRONTEND_STORAGE_V1

    function canUploadDataset() {

        return Boolean(
            state.storage &&
            state.storage.upload_available === true
        );

    }

    function validateStorageAllowance(file) {

        const storage = state.storage;

        if (!storage) {

            throw new Error(
                "Storage information is unavailable. " +
                "Refresh dataset history and try again."
            );

        }

        if (storage.dataset_limit_reached) {

            throw new Error(
                "Dataset limit reached. Upgrade your plan."
            );

        }

        if (!canUploadDataset()) {

            throw new Error(
                "Your subscription storage is full."
            );

        }

        const maximumBytes =
            storage.maximum_file_size_mb * 1024 * 1024;

        if (file.size > maximumBytes) {

            throw new Error(
                "Your plan allows files up to " +
                storage.maximum_file_size_mb +
                " MB."
            );

        }

        if (file.size > storage.remaining_bytes) {

            throw new Error(
                "Not enough storage available. " +
                "Select a smaller file or upgrade your plan."
            );

        }

    }

'''

    updated = replace_once(

        updated,

        r'    function validateFile\(file\)',

        helper +
        "    function validateFile(file)",

        "Storage allowance validation"

    )

    # ==========================================
    # VALIDATE DYNAMIC FILE LIMITS
    # ==========================================

    updated = replace_once(

        updated,

        r'if \(file\.size > MAX_FILE_SIZE\)\s*\{'
        r'\s*throw new Error\(\s*'
        r'"File size must not exceed 15 MB\."'
        r'\s*\);\s*\}',

        '''if (file.size > MAX_FILE_SIZE) {

            throw new Error(
                "File exceeds the platform size limit."
            );

        }

        validateStorageAllowance(file);''',

        "Dynamic file size and storage validation"

    )

    # ==========================================
    # DYNAMIC STORAGE DASHBOARD
    # ==========================================

    storage_function = '''

    function renderStorage(storage) {

        const valid = [

            storage.maximum_bytes,
            storage.remaining_bytes,
            storage.maximum_file_size_mb,
            storage.dataset_count,
            storage.maximum_datasets,
            storage.remaining_datasets

        ].every(value =>

            Number.isSafeInteger(value) && value >= 0

        );

        if (
            !valid ||
            storage.maximum_bytes <= 0 ||
            storage.maximum_file_size_mb <= 0 ||
            typeof storage.upload_available !== "boolean"
        ) {

            state.storage = null;

            $("uploadButton").disabled = true;

            throw new Error(
                "Storage limits could not be verified."
            );

        }

        state.storage = storage;

        const raw = Number(
            storage.usage_percentage || 0
        );

        const percentage = Number.isFinite(raw)

            ? Math.max(0, raw)

            : 0;

        setText(
            "storagePercentage",
            percentage.toFixed(1) + "%"
        );

        $("storageProgress").style.width =
            Math.min(100, percentage) + "%";

        setText(

            "storageDescription",

            formatNumber(storage.used_mb) +

            " / " +

            formatNumber(storage.maximum_mb) +

            " MB used"

        );

        let panel = $("marketnovaStoragePanel");

        if (!panel) {

            panel = element(
                "section",
                null,
                "insight-card"
            );

            panel.id = "marketnovaStoragePanel";

            panel.setAttribute(
                "aria-live",
                "polite"
            );

            $("uploadSection").prepend(panel);

        }

        panel.replaceChildren();

        const plan = String(
            storage.plan || "Unknown"
        );

        panel.appendChild(

            element(
                "h3",
                plan.charAt(0).toUpperCase() +
                plan.slice(1) +
                " Plan - Dataset Storage"
            )

        );

        panel.appendChild(

            element(
                "p",
                "Datasets: " +
                storage.dataset_count +
                " / " +
                storage.maximum_datasets
            )

        );

        panel.appendChild(

            element(
                "p",
                "Available dataset slots: " +
                storage.remaining_datasets
            )

        );

        panel.appendChild(

            element(
                "p",
                "Maximum file size: " +
                storage.maximum_file_size_mb +
                " MB"
            )

        );

        panel.appendChild(

            element(
                "p",
                "Remaining storage: " +
                formatNumber(storage.remaining_mb) +
                " MB"
            )

        );

        const available = canUploadDataset();

        panel.appendChild(

            element(
                "p",

                available

                    ? "Dataset uploads available."

                    : "Upload limit reached. Upgrade your plan."

            )

        );

        const link = element(
            "a",
            "View Subscription Plans"
        );

        link.href = "/pricing";

        panel.appendChild(link);

        $("uploadButton").disabled =

            state.busy ||
            !state.selectedFile ||
            !available;

        if (state.selectedFile) {

            try {

                validateStorageAllowance(
                    state.selectedFile
                );

            } catch (error) {

                removeFile();

                showMessage(
                    error.message,
                    "warning"
                );

            }

        }

    }

'''

    updated = replace_once(

        updated,

        r'    function renderStorage\(storage\)'
        r'\s*\{.*?\n    \}',

        storage_function,

        "Dynamic storage dashboard"

    ) if False else updated

    # Replace only the original storage function.

    pattern = (
        r'    function renderStorage\(storage\)'
        r'\s*\{[\s\S]*?\n    \}'
    )

    updated = replace_once(

        updated,

        pattern,

        storage_function,

        "Dynamic storage dashboard"

    )

    # ==========================================
    # FAIL CLOSED IF STORAGE REQUEST FAILS
    # ==========================================

    updated = replace_once(

        updated,

        r'renderStorage\(\s*result\.storage \|\| \{\}'
        r'\s*\);\s*\}\s*catch \(error\) \{',

        '''renderStorage(
                result.storage || {}
            );

        } catch (error) {

            state.storage = null;

            $("uploadButton").disabled = true;

            const panel = $("marketnovaStoragePanel");

            if (panel) {

                panel.replaceChildren(

                    element(
                        "p",
                        "Storage information unavailable. " +
                        "Refresh dataset history."
                    )

                );

            }''',

        "Storage request failure protection"

    )

    # ==========================================
    # INITIAL UPLOAD LOCK
    # ==========================================

    updated = replace_once(

        updated,

        r'function initialize\(\)\s*\{',

        '''function initialize() {

        $("uploadButton").disabled = true;''',

        "Initial upload protection"

    )

    # ==========================================
    # AUTOMATIC BACKUP
    # ==========================================

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = BACKUP_DIR / (
        f"dataset_frontend_before_storage_{timestamp}.js"
    )

    shutil.copy2(JS_FILE, backup)

    print(f"[PASS] Backup created: {backup}")

    # ==========================================
    # SAVE AND VERIFY
    # ==========================================

    try:

        JS_FILE.write_text(
            updated,
            encoding="utf-8"
        )

        saved = JS_FILE.read_text(
            encoding="utf-8"
        )

        if saved != updated or MARKER not in saved:

            raise RuntimeError(
                "File verification failed."
            )

        node = shutil.which("node")

        if node:

            subprocess.run(
                [node, "--check", str(JS_FILE)],
                check=True
            )

            print("[PASS] JavaScript syntax verified")

        else:

            print(
                "[SKIP] Node.js unavailable. "
                "Browser verification required."
            )

    except Exception:

        shutil.copy2(backup, JS_FILE)

        print("[ROLLBACK] Original file restored")

        raise

    print("[PASS] Dynamic frontend saved")

    print("=" * 60)
    print("DYNAMIC STORAGE INTEGRATION COMPLETED")
    print("=" * 60)

    print("http://127.0.0.1:8501/dataset-analyzer")


if __name__ == "__main__":

    integrate()