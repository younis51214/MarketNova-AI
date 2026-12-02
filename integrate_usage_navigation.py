# ==============================================
# MARKETNOVA AI
# USAGE DASHBOARD NAVIGATION INTEGRATION
# ==============================================

import re
import shutil

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


BACKUP_DIR = Path("instance/backups")

TEMPLATES = [
    Path("templates/dashboard.html"),
    Path("templates/subscription.html")
]


USAGE_SECTION = """
<!-- MARKETNOVA_USAGE_NAVIGATION_START -->

<section class="mn-usage-navigation">

    <div class="mn-usage-information">

        <div class="mn-usage-icon">
            &#128202;
        </div>

        <div>

            <h3>Usage &amp; Limits</h3>

            <p>
                Monitor your resource usage,
                remaining allowances and subscription limits.
            </p>

        </div>

    </div>

    <a href="/usage-limits"
       class="mn-usage-button">

        View Usage Dashboard &rarr;

    </a>

</section>

<!-- MARKETNOVA_USAGE_NAVIGATION_END -->
"""


USAGE_STYLE = """
<style id="mn-usage-navigation-style">

    .mn-usage-navigation {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 20px;
        padding: 24px;
        margin: 24px 0;
        border: 1px solid #334155;
        border-radius: 16px;
        background: linear-gradient(
            135deg,
            #10253b,
            #171c39
        );
        color: #f1f5f9;
    }

    .mn-usage-information {
        display: flex;
        align-items: center;
        gap: 16px;
    }

    .mn-usage-icon {
        width: 52px;
        height: 52px;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        background: #12334a;
        border-radius: 12px;
        font-size: 25px;
    }

    .mn-usage-information h3 {
        font-size: 19px;
        color: #f1f5f9;
        margin: 0 0 5px;
    }

    .mn-usage-information p {
        color: #94a3b8;
        font-size: 13px;
        line-height: 1.6;
        margin: 0;
    }

    .mn-usage-button {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 12px 20px;
        background: linear-gradient(
            135deg,
            #0369a1,
            #4f46e5
        );
        color: #ffffff !important;
        border-radius: 9px;
        text-decoration: none;
        font-size: 13px;
        font-weight: 600;
        transition: 0.2s;
    }

    .mn-usage-button:hover {
        filter: brightness(1.15);
    }

    .mn-usage-button:focus-visible {
        outline: 2px solid #38bdf8;
        outline-offset: 4px;
    }

    @media (max-width: 650px) {

        .mn-usage-navigation {
            padding: 18px;
        }

        .mn-usage-button {
            width: 100%;
        }

    }

    @media (prefers-reduced-motion: reduce) {

        .mn-usage-button {
            transition: none;
        }

    }

</style>
"""


def integrate_template(file):

    if not file.is_file():

        print(f"[SKIP] File not found: {file}")

        return False

    original = file.read_text(
        encoding="utf-8"
    )

    if "MARKETNOVA_USAGE_NAVIGATION_START" in original:

        print(f"[PASS] Already integrated: {file}")

        return True

    # Find the main dashboard container

    main_tags = list(
        re.finditer(
            r"<main\b[^>]*>",
            original,
            flags=re.IGNORECASE
        )
    )

    if len(main_tags) != 1:

        print(f"[SKIP] Main container not identified: {file}")

        return False

    # Insert usage dashboard section

    position = main_tags[0].end()

    updated = (
        original[:position]
        + "\n"
        + USAGE_SECTION
        + original[position:]
    )

    # Add styling

    if 'id="mn-usage-navigation-style"' not in updated:

        head_match = re.search(
            r"</head\s*>",
            updated,
            flags=re.IGNORECASE
        )

        if head_match:

            position = head_match.start()

            updated = (
                updated[:position]
                + USAGE_STYLE
                + "\n"
                + updated[position:]
            )

        else:

            main_match = re.search(
                r"<main\b[^>]*>",
                updated,
                flags=re.IGNORECASE
            )

            position = main_match.end()

            updated = (
                updated[:position]
                + USAGE_STYLE
                + updated[position:]
            )

    # Validate Jinja template syntax

    Environment().parse(updated)

    # Create automatic backup

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = BACKUP_DIR / (
        f"{file.stem}_before_usage_nav_{timestamp}.html"
    )

    shutil.copy2(file, backup)

    # Save and validate

    try:

        file.write_text(
            updated,
            encoding="utf-8"
        )

        Environment().parse(
            file.read_text(encoding="utf-8")
        )

    except Exception:

        shutil.copy2(backup, file)

        raise

    print(f"[PASS] Backup created: {backup}")

    print(f"[PASS] Navigation integrated: {file}")

    return True


def main():

    print("=" * 60)
    print("MARKETNOVA AI - USAGE NAVIGATION")
    print("=" * 60)

    completed = 0

    for file in TEMPLATES:

        if integrate_template(file):

            completed += 1

    print("=" * 60)

    print(
        f"Templates integrated: {completed}/{len(TEMPLATES)}"
    )

    if completed == len(TEMPLATES):

        print("NAVIGATION INTEGRATION COMPLETED")

    else:

        print("Some templates require further inspection.")

    print("=" * 60)

    print("Dashboard:")
    print("http://127.0.0.1:8501/dashboard")

    print("Subscription:")
    print("http://127.0.0.1:8501/my-subscription")

    print("Usage Dashboard:")
    print("http://127.0.0.1:8501/usage-limits")


if __name__ == "__main__":

    main()