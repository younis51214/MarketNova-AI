
from pathlib import Path
from datetime import datetime
import shutil


path = Path(
    "templates/modules/dataset_analyzer.html"
)

if not path.is_file():

    raise SystemExit(
        "Dataset Analyzer HTML file not found."
    )


html = path.read_text(
    encoding="utf-8"
)


css_link = """
    <link rel="stylesheet"
          href="{{ url_for('static', filename='css/modules/dataset_responsive.css') }}">
"""


js_link = """
    <script
        src="{{ url_for('static', filename='js/modules/dataset_theme.js') }}">
    </script>
"""


if html.count("</head>") != 1:

    raise SystemExit(
        "Unable to locate the HTML head safely."
    )


updated = html


if "css/modules/dataset_responsive.css" not in updated:

    updated = updated.replace(

        "</head>",

        css_link + "\n</head>",

        1

    )


if "js/modules/dataset_theme.js" not in updated:

    updated = updated.replace(

        "</head>",

        js_link + "\n</head>",

        1

    )


if updated == html:

    print(
        "Theme system already integrated."
    )

else:

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = path.with_name(

        f"{path.name}.{timestamp}.bak"

    )

    shutil.copy2(
        path,
        backup
    )

    path.write_text(
        updated,
        encoding="utf-8"
    )

    print(
        "HTML backup created:", backup
    )

    print(
        "Responsive CSS connected successfully."
    )

    print(
        "Theme JavaScript connected successfully."
    )


print(
    "MarketNova AI theme integration completed."
)
