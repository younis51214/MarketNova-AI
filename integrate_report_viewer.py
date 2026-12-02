import re
import shutil
import subprocess
import sys

from pathlib import Path
from datetime import datetime


template = Path(
    "templates/modules/analysis_history.html"
)

javascript = Path(
    "static/js/modules/analysis_history.js"
)

viewer_js = Path(
    "static/js/modules/report_viewer.js"
)

viewer_css = Path(
    "static/css/modules/report_viewer.css"
)


for path in (
    template,
    javascript,
    viewer_js,
    viewer_css
):

    if not path.is_file() or path.stat().st_size == 0:

        raise RuntimeError(
            f"Required file missing or empty: {path}"
        )


html = template.read_text(encoding="utf-8")

js = javascript.read_text(encoding="utf-8")

marker = "MARKETNOVA_REPORT_VIEWER_V1"


if marker in html and marker in js:

    print("[PASS] Report Viewer already integrated.")

    raise SystemExit(0)


if marker in html or marker in js:

    raise RuntimeError(
        "Partial integration detected."
    )


# Locate the existing raw JSON renderer.

pattern = re.compile(

    r'\$\("detailContent"\)\.replaceChildren\('

    r'\s*element\('

    r'\s*"pre",'

    r'\s*JSON\.stringify\(data\.result,\s*null,\s*2\),'

    r'\s*"history-result"'

    r'\s*\)\s*\);'
)


matches = list(pattern.finditer(js))


if len(matches) != 1:

    raise RuntimeError(
        "Existing report renderer not recognized."
    )


replacement = '''

            // MARKETNOVA_REPORT_VIEWER_V1

            if (window.MarketNovaReportViewer) {

                window.MarketNovaReportViewer.render(

                    $("detailContent"),

                    data.analysis,

                    data.result
                );

            } else {

                $("detailContent").replaceChildren(

                    element(

                        "pre",

                        JSON.stringify(data.result, null, 2),

                        "history-result"
                    )
                );
            }

'''


updated_js = pattern.sub(
    lambda match: replacement,
    js,
    count=1
)


# Add stylesheet without changing existing theme.

if html.count("</head>") != 1:

    raise RuntimeError(
        "Template head could not be identified."
    )


stylesheet = '''

    <!-- MARKETNOVA_REPORT_VIEWER_V1 -->

    <link rel="stylesheet"
          href="{{ url_for('static', filename='css/modules/report_viewer.css') }}">

'''


updated_html = html.replace(

    "</head>",

    stylesheet + "\n</head>",

    1
)


# Load viewer before the existing history script.

script_pattern = re.compile(

    r"<script\b[^>]*analysis_history\.js[^>]*>"

    r"\s*</script>",

    re.IGNORECASE
)


script_matches = list(
    script_pattern.finditer(updated_html)
)


if len(script_matches) != 1:

    raise RuntimeError(
        "History JavaScript tag not recognized."
    )


viewer_tag = '''

    <script src="{{ url_for('static', filename='js/modules/report_viewer.js') }}"></script>

'''


updated_html = script_pattern.sub(

    lambda match: viewer_tag + match.group(0),

    updated_html,

    count=1
)


backup = Path("instance/backups") / (

    "report_viewer_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)


backup.mkdir(
    parents=True,
    exist_ok=False
)


shutil.copy2(
    template,
    backup / template.name
)

shutil.copy2(
    javascript,
    backup / javascript.name
)


try:

    template.write_text(
        updated_html,
        encoding="utf-8"
    )

    javascript.write_text(
        updated_js,
        encoding="utf-8"
    )

    node = shutil.which("node")

    if node:

        for path in (viewer_js, javascript):

            subprocess.run(

                [node, "--check", str(path)],

                check=True
            )

        print("[PASS] JavaScript syntax verified.")

    else:

        print("[SKIP] Node.js syntax checker unavailable.")


    subprocess.run(

        [

            sys.executable,

            "-c",

            """
from app import app

app.jinja_env.get_template(
    "modules/analysis_history.html"
)

client = app.test_client()

for asset in (
    "/static/js/modules/report_viewer.js",
    "/static/css/modules/report_viewer.css"
):

    response = client.get(asset)

    assert response.status_code == 200

    assert len(response.data) > 0

    print("[PASS]", asset)

response = client.get("/analysis-history")

assert response.status_code in (302, 401, 403)

print("[PASS] History authentication preserved.")

print("[PASS] Report Viewer template validated.")
"""
        ],

        check=True
    )

except Exception:

    shutil.copy2(
        backup / template.name,
        template
    )

    shutil.copy2(
        backup / javascript.name,
        javascript
    )

    print("[ROLLBACK] Original files restored.")

    raise


print("=" * 60)

print("PROFESSIONAL REPORT VIEWER INTEGRATED")

print("Backup:", backup)

print("=" * 60)