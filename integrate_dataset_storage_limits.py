# ==============================================
# MARKETNOVA AI
# SUBSCRIPTION STORAGE SECURITY INTEGRATION
# Intelligence Beyond Data
# ==============================================

import ast
import re
import shutil

from pathlib import Path
from datetime import datetime


SERVICE_FILE = Path(
    "services/dataset_service.py"
)

BACKUP_DIR = Path(
    "instance/backups"
)

MARKER = "MARKETNOVA_DYNAMIC_STORAGE_V1"


# ==============================================
# SAFE REPLACEMENT HELPER
# ==============================================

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


# ==============================================
# AUTOMATIC INTEGRATION
# ==============================================

def integrate():

    print("=" * 60)

    print("MARKETNOVA AI - DATASET STORAGE SECURITY")

    print("=" * 60)

    if not SERVICE_FILE.is_file():

        raise FileNotFoundError(
            SERVICE_FILE
        )

    original = SERVICE_FILE.read_text(
        encoding="utf-8-sig"
    )

    if MARKER in original:

        print("[PASS] Storage security already integrated.")

        return

    updated = original

    # ==========================================
    # IMPORT CENTRAL PERMISSION ENGINE
    # ==========================================

    updated = replace_once(

        updated,

        r'from flask import current_app',

        '''from flask import current_app

from flask_login import current_user

from access_control import (
    get_effective_plan,
    is_verified_account
)

from plan_permissions import get_plan_limits''',

        "Central subscription permission imports"

    )

    # ==========================================
    # DYNAMIC STORAGE LIMITS
    # ==========================================

    storage_helper = '''

# MARKETNOVA_DYNAMIC_STORAGE_V1

def get_dataset_plan_limits(user_id):

    if not is_verified_account():

        raise DatasetError(
            "A verified account is required."
        )

    if current_user.id != user_id:

        raise DatasetError(
            "Unauthorized storage access."
        )

    plan = get_effective_plan()

    limits = get_plan_limits(plan)

    required_keys = (
        "dataset_files",
        "max_file_size_mb",
        "storage_mb"
    )

    for key in required_keys:

        value = limits.get(key)

        if type(value) is not int or value <= 0:

            raise DatasetError(
                "Storage configuration is unavailable."
            )

    return {

        "plan": plan,

        "maximum_datasets": min(
            limits["dataset_files"],
            MAX_DATASETS
        ),

        "maximum_file_size": min(
            limits["max_file_size_mb"] * 1024 * 1024,
            MAX_FILE_SIZE
        ),

        "maximum_storage": min(
            limits["storage_mb"] * 1024 * 1024,
            MAX_USER_STORAGE
        )

    }


'''

    updated = replace_once(

        updated,

        r'def upload_dataset\(user_id, uploaded_file\):',

        storage_helper +
        "def upload_dataset(user_id, uploaded_file):",

        "Dynamic subscription storage engine"

    )

    # ==========================================
    # LOAD USER PLAN DURING UPLOAD
    # ==========================================

    updated = replace_once(

        updated,

        r'(?:    )?saved_path = None'
        r'\s*try:\s*validate_user\(user_id\)',

        '''    saved_path = None

    try:

        validate_user(user_id)

        plan_limits = get_dataset_plan_limits(
            user_id
        )

        maximum_datasets = (
            plan_limits["maximum_datasets"]
        )

        maximum_file_size = (
            plan_limits["maximum_file_size"]
        )

        maximum_storage = (
            plan_limits["maximum_storage"]
        )''',

        "User subscription verification"

    )

    # ==========================================
    # DATASET COUNT ENFORCEMENT
    # ==========================================

    updated = replace_once(

        updated,

        r'if dataset_count >= MAX_DATASETS:',

        'if dataset_count >= maximum_datasets:',

        "Subscription dataset count limit"

    )

    updated = replace_once(

        updated,

        r'"Maximum dataset limit reached\."',

        '''f"Your plan allows a maximum of "
                f"{maximum_datasets} datasets. "
                "Upgrade your subscription to upload more."''',

        "Dataset limit error message"

    )

    # ==========================================
    # TOTAL STORAGE ENFORCEMENT
    # ==========================================

    updated = replace_once(

        updated,

        r'MAX_USER_STORAGE - used_storage',

        'maximum_storage - used_storage',

        "Subscription total storage limit"

    )

    updated = replace_once(

        updated,

        r'"Your dataset storage is full\."',

        '''"Your subscription storage is full. "
                "Upgrade your plan to increase storage."''',

        "Storage limit error message"

    )

    # ==========================================
    # INDIVIDUAL FILE SIZE ENFORCEMENT
    # ==========================================

    updated = replace_once(

        updated,

        r'if file_size > MAX_FILE_SIZE:',

        'if file_size > maximum_file_size:',

        "Subscription file size limit"

    )

    updated = replace_once(

        updated,

        r'"File exceeds the 15 MB limit\."',

        '''f"Your plan allows files up to "
                        f"{maximum_file_size // (1024 * 1024)} MB. "
                        "Select a smaller file or upgrade your plan."''',

        "Dynamic file size error message"

    )

    # ==========================================
    # UPDATE STORAGE STATISTICS
    # ==========================================

    tree = ast.parse(updated)

    functions = [

        node for node in tree.body

        if isinstance(node, ast.FunctionDef)

        and node.name == "get_storage_statistics"

    ]

    if len(functions) != 1:

        raise RuntimeError(
            "Storage statistics function not found."
        )

    node = functions[0]

    statistics_code = '''def get_storage_statistics(user_id):

    validate_user(user_id)

    limits = get_dataset_plan_limits(user_id)

    maximum_storage = limits["maximum_storage"]

    maximum_datasets = limits["maximum_datasets"]

    maximum_file_size = limits["maximum_file_size"]

    used = get_user_storage(user_id)

    count = Dataset.query.filter_by(

        user_id=user_id

    ).count()

    remaining_storage = max(

        0,

        maximum_storage - used

    )

    remaining_datasets = max(

        0,

        maximum_datasets - count

    )

    return {

        "plan": limits["plan"],

        "dataset_count": count,

        "maximum_datasets": maximum_datasets,

        "remaining_datasets": remaining_datasets,

        "used_bytes": used,

        "maximum_bytes": maximum_storage,

        "remaining_bytes": remaining_storage,

        "used_mb": round(
            used / (1024 * 1024),
            2
        ),

        "maximum_mb": round(
            maximum_storage / (1024 * 1024),
            2
        ),

        "remaining_mb": round(
            remaining_storage / (1024 * 1024),
            2
        ),

        "maximum_file_size_mb": (
            maximum_file_size // (1024 * 1024)
        ),

        "usage_percentage": round(
            used / maximum_storage * 100,
            2
        ),

        "storage_limit_reached": (
            used >= maximum_storage
        ),

        "dataset_limit_reached": (
            count >= maximum_datasets
        ),

        "upload_available": (
            remaining_storage > 0
            and remaining_datasets > 0
        ),

        "upgrade_url": "/pricing",

        "usage_url": "/usage-limits"

    }

'''

    lines = updated.splitlines(
        keepends=True
    )

    lines[
        node.lineno - 1:node.end_lineno
    ] = [statistics_code]

    updated = "".join(lines)

    print("[PASS] Dynamic storage statistics")

    # ==========================================
    # VALIDATE PYTHON CODE
    # ==========================================

    compile(

        updated,

        str(SERVICE_FILE),

        "exec"

    )

    print("[PASS] Python syntax verified")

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

        f"dataset_service_before_limits_{timestamp}.py"

    )

    shutil.copy2(

        SERVICE_FILE,

        backup

    )

    print(f"[PASS] Backup created: {backup}")

    # ==========================================
    # SAVE AND VERIFY
    # ==========================================

    try:

        SERVICE_FILE.write_text(

            updated,

            encoding="utf-8"

        )

        saved = SERVICE_FILE.read_text(

            encoding="utf-8"

        )

        compile(

            saved,

            str(SERVICE_FILE),

            "exec"

        )

        if MARKER not in saved:

            raise RuntimeError(
                "Integration marker missing."
            )

        from app import app

        from services.dataset_service import (
            get_dataset_plan_limits,
            get_storage_statistics
        )

        if not callable(get_dataset_plan_limits):

            raise RuntimeError(
                "Storage permission engine unavailable."
            )

        print("[PASS] Application import successful")

    except Exception:

        shutil.copy2(

            backup,

            SERVICE_FILE

        )

        print("[ROLLBACK] Original service restored")

        raise

    print("=" * 60)

    print("STORAGE SECURITY INTEGRATION COMPLETED")

    print("=" * 60)

    print("Dataset Analyzer:")

    print("http://127.0.0.1:8501/dataset-analyzer")

    print("Usage Dashboard:")

    print("http://127.0.0.1:8501/usage-limits")


if __name__ == "__main__":

    integrate()