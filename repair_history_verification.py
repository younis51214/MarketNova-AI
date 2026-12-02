import ast
import shutil

from pathlib import Path
from datetime import datetime


path = Path("integrate_all_history.py")

source = path.read_text(encoding="utf-8")


old = 'fn.__name__ == "save_central_analysis_history"'

new = 'getattr(fn, "__name__", "") == "save_central_analysis_history"'


if new in source:

    print("[PASS] Verification already repaired.")

    raise SystemExit(0)


if source.count(old) != 1:

    raise RuntimeError(
        "Verification statement not recognized."
    )


updated = source.replace(old, new)

ast.parse(updated)


backup = Path("instance/backups") / (

    "history_verification_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)


backup.mkdir(
    parents=True,
    exist_ok=False
)


shutil.copy2(
    path,
    backup / path.name
)


path.write_text(
    updated,
    encoding="utf-8"
)


print("[PASS] functools.partial compatibility fixed.")

print("[PASS] Integration script syntax validated.")

print("Backup:", backup)

print("HISTORY VERIFICATION REPAIR COMPLETED")