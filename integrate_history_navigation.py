import re
import shutil

from pathlib import Path
from datetime import datetime

from app import app


path = Path("templates/dashboard.html")

source = path.read_text(encoding="utf-8")

marker = "MARKETNOVA_HISTORY_NAVIGATION_V1"


if marker in source:

    print("[PASS] History navigation already integrated.")

    raise SystemExit(0)


matches = list(

    re.finditer(
        r"<main\b[^>]*>",
        source,
        re.IGNORECASE
    )
)


if len(matches) != 1:

    raise RuntimeError(
        "Dashboard main section not recognized."
    )


position = matches[0].end()


component = """

<!-- MARKETNOVA_HISTORY_NAVIGATION_V1 -->

<section style="
    margin:24px 0;
    padding:24px;
    border:1px solid #334155;
    border-radius:18px;
    background:linear-gradient(135deg,#111d32,#0b1324);
    color:#e2e8f0;
">

    <div style="
        display:flex;
        align-items:center;
        justify-content:space-between;
        flex-wrap:wrap;
        gap:20px;
    ">

        <div>

            <span style="
                color:#67e8f9;
                font-size:12px;
                letter-spacing:2px;
            ">

                INTELLIGENCE WORKSPACE

            </span>

            <h2 style="margin:10px 0;">

                Analysis History

            </h2>

            <p style="color:#94a3b8;">

                Review your saved forecasts and marketing
                intelligence results.

            </p>

        </div>

        <a href="/analysis-history"
           style="
               background:#0369a1;
               color:white;
               padding:14px 22px;
               border-radius:10px;
               text-decoration:none;
               font-weight:600;
           ">

            View Analysis History

        </a>

    </div>

</section>

"""


updated = (

    source[:position]

    + component

    + source[position:]
)


app.jinja_env.parse(updated)


backup = Path("instance/backups") / (

    "history_navigation_"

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


try:

    path.write_text(
        updated,
        encoding="utf-8"
    )

    app.jinja_env.parse(
        path.read_text(encoding="utf-8")
    )

except Exception:

    shutil.copy2(
        backup / path.name,
        path
    )

    raise


print("[PASS] Dashboard navigation integrated.")

print("[PASS] Dashboard template validated.")

print("Backup:", backup)