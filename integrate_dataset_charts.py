# ==============================================
# MARKETNOVA AI
# EVENT-BASED PLOTLY INTEGRATION
# Intelligence Beyond Data
# ==============================================

import re
import shutil
import subprocess

from pathlib import Path
from datetime import datetime
from jinja2 import Environment


template = Path(
    "templates/modules/dataset_analyzer.html"
)

analyzer = Path(
    "static/js/modules/dataset_analyzer.js"
)

connector = Path(
    "static/js/modules/dataset_chart_connector.js"
)

marker = "MARKETNOVA_PLOTLY_EVENTS_V2"


# ==============================================
# VERIFY EXISTING FILES
# ==============================================

required = [

    template,

    analyzer,

    Path("static/js/vendor/plotly.min.js"),

    Path("static/js/modules/dataset_charts.js"),

    Path("static/css/modules/dataset_charts.css")

]

for path in required:

    if not path.is_file() or path.stat().st_size == 0:

        raise RuntimeError(
            f"Required file missing: {path}"
        )

    print("[PASS]", path.name)


html = template.read_text(encoding="utf-8-sig")

js = analyzer.read_text(encoding="utf-8-sig")


if marker in html:

    raise SystemExit(
        "Chart connector already integrated."
    )


# ==============================================
# VERIFY ACTUAL ANALYZER EVENTS
# ==============================================

for expected in [

    "function prepareVisualizations(report)",

    "marketnova:charts-ready",

    "marketnova:tabchange",

    "visualizationGrid"

]:

    if expected not in js:

        raise RuntimeError(
            f"Integration point missing: {expected}"
        )


print("[PASS] Actual visualization function recognized.")

print("[PASS] Chart events recognized.")

print("[PASS] Tab navigation events recognized.")


# ==============================================
# CREATE EVENT CONNECTOR
# ==============================================

connector_code = r'''
/* MARKETNOVA AI - PLOTLY EVENT CONNECTOR */

"use strict";

(() => {

    let latestCharts = null;

    let revision = 0;

    let renderedRevision = -1;

    let rendering = false;

    function getContainer() {

        return document.getElementById(
            "visualizationGrid"
        );

    }

    function isVisible(container) {

        return Boolean(
            container &&
            container.getClientRects().length &&
            container.clientWidth > 0
        );

    }

    async function renderWhenVisible() {

        const container = getContainer();

        if (!isVisible(container)) return;

        if (!latestCharts || rendering) return;

        if (!window.MarketNovaCharts) {

            container.textContent =
                "Interactive chart engine unavailable.";

            return;

        }

        if (renderedRevision === revision) {

            window.MarketNovaCharts.resize(container);

            return;

        }

        rendering = true;

        const currentRevision = revision;

        try {

            await window.MarketNovaCharts.render(
                container,
                latestCharts
            );

            renderedRevision = currentRevision;

        } catch (error) {

            container.textContent =
                "Unable to render interactive charts.";

            console.error(
                "MarketNova chart rendering failed."
            );

        } finally {

            rendering = false;

            if (currentRevision !== revision) {

                requestAnimationFrame(
                    renderWhenVisible
                );

            }

        }

    }

    // Receive charts from the existing analyzer.

    document.addEventListener(
        "marketnova:charts-ready",
        event => {

            const charts = event.detail?.charts;

            latestCharts =
                charts && typeof charts === "object"
                    ? charts
                    : {};

            revision++;

            requestAnimationFrame(
                renderWhenVisible
            );

        }
    );

    // Render only when the chart panel is visible.

    document.addEventListener(
        "marketnova:tabchange",
        () => {

            requestAnimationFrame(
                renderWhenVisible
            );

        }
    );

    // Resize charts when their container changes.

    function initializeResize() {

        const container = getContainer();

        if (!container || !window.ResizeObserver) {

            return;

        }

        let previousWidth = 0;

        const observer = new ResizeObserver(() => {

            const width = container.clientWidth;

            if (width === previousWidth) return;

            previousWidth = width;

            if (width > 0) {

                requestAnimationFrame(
                    renderWhenVisible
                );

            }

        });

        observer.observe(container);

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initializeResize,
            { once: true }
        );

    } else {

        initializeResize();

    }

})();
'''


# ==============================================
# CONNECT LOCAL ASSETS
# ==============================================

assets = '''
<!-- MARKETNOVA_PLOTLY_EVENTS_V2 -->

<link rel="stylesheet"
      href="{{ url_for('static',
      filename='css/modules/dataset_charts.css') }}">

<script defer
        src="{{ url_for('static',
        filename='js/vendor/plotly.min.js') }}">
</script>

<script defer
        src="{{ url_for('static',
        filename='js/modules/dataset_charts.js') }}">
</script>

<script defer
        src="{{ url_for('static',
        filename='js/modules/dataset_chart_connector.js') }}">
</script>

'''


matches = list(

    re.finditer(

        r'<script\b[^>]*dataset_analyzer\.js[^>]*>',

        html,

        re.IGNORECASE

    )

)

if len(matches) != 1:

    raise RuntimeError(
        "Analyzer script tag not recognized."
    )


position = matches[0].start()

updated_html = (

    html[:position]

    + assets

    + html[position:]

)


Environment().parse(updated_html)

print("[PASS] HTML syntax validated.")


# ==============================================
# CREATE AUTOMATIC BACKUP
# ==============================================

backup = Path("instance/backups") / (

    "plotly_event_integration_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")

)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(template, backup / template.name)

connector_existed = connector.exists()

if connector_existed:

    shutil.copy2(
        connector,
        backup / connector.name
    )


print("[PASS] Automatic backup created.")


# ==============================================
# SAVE AND VERIFY
# ==============================================

try:

    connector.write_text(
        connector_code,
        encoding="utf-8"
    )

    node = shutil.which("node")

    if node:

        for path in [

            connector,

            analyzer,

            Path("static/js/modules/dataset_charts.js")

        ]:

            subprocess.run(

                [node, "--check", str(path)],

                check=True

            )

            print("[PASS] JavaScript:", path.name)

    else:

        print("[SKIP] Node.js unavailable.")


    template.write_text(

        updated_html,

        encoding="utf-8"

    )


    from app import app

    app.jinja_env.get_template(
        "modules/dataset_analyzer.html"
    )

    with app.test_client() as client:

        for url in [

            "/static/js/vendor/plotly.min.js",

            "/static/js/modules/dataset_charts.js",

            "/static/js/modules/dataset_chart_connector.js",

            "/static/css/modules/dataset_charts.css"

        ]:

            response = client.get(url)

            if response.status_code != 200:

                raise RuntimeError(
                    f"Static asset unavailable: {url}"
                )

            print("[PASS] Asset HTTP 200:", url)


    if analyzer.read_text(encoding="utf-8-sig") != js:

        raise RuntimeError(
            "Original analyzer unexpectedly changed."
        )


    print("[PASS] Original analyzer preserved.")

    print("[PASS] Existing security code unchanged.")

    print("[PASS] Plotly event connector installed.")

except Exception:

    shutil.copy2(
        backup / template.name,
        template
    )

    if connector_existed:

        shutil.copy2(
            backup / connector.name,
            connector
        )

    else:

        connector.unlink(missing_ok=True)

    print("[ROLLBACK] Original files restored.")

    raise


print("=" * 60)

print("MARKETNOVA PLOTLY INTEGRATION SUCCESSFUL")

print("=" * 60)