from pathlib import Path
from datetime import datetime
import shutil


html_path = Path(
    "templates/modules/predictive_intelligence.html"
)

js_path = Path(
    "static/js/modules/predictive_intelligence.js"
)

marker = "MARKETNOVA_ADVANCED_FORECAST_V2"

html = html_path.read_text(encoding="utf-8")

js = js_path.read_text(encoding="utf-8")


def replace_once(source, old, new):

    if source.count(old) != 1:

        raise RuntimeError(
            "Expected integration location not found: "
            + old[:100]
        )

    return source.replace(old, new, 1)


if marker in html and marker in js:

    print("[PASS] Frontend already integrated.")

    raise SystemExit(0)


if marker in html or marker in js:

    raise RuntimeError(
        "Partial integration detected. Inspect backups."
    )


html = replace_once(

    html,

    '<select id="forecastHorizon">',

    '''<select id="forecastHorizon">

        <option value="60">Next 60 Days</option>

        <option value="90">Next 90 Days</option>'''
)


html = replace_once(

    html,

    '<div class="actions">',

    '''
    <!-- MARKETNOVA_ADVANCED_FORECAST_V2 -->

    <div class="forecast-inputs">

        <label>
            Date Column

            <select id="forecastDateColumn" required disabled>
                <option value="">Select dataset first</option>
            </select>
        </label>

        <label>
            Revenue Column

            <select id="forecastRevenueColumn" required disabled>
                <option value="">Select dataset first</option>
            </select>
        </label>

    </div>

    <p class="muted">
        Confirm that revenue rows are additive and use
        a consistent currency and reporting period.
    </p>

    <label>
        <input type="checkbox" id="forecastConfirm" required>
        I confirm the selected columns and data assumptions.
    </label>

    <div class="actions">
    '''
)


html = replace_once(

    html,

    "Requires at least 30 historical days",

    "Requires at least 60 continuous historical days"
)


html = replace_once(

    html,

    "<h2>Daily Forecast</h2>",

    '''
    <h2>Daily Forecast</h2>

    <button type="button"
            class="primary"
            id="forecastDownload"
            disabled>

        Download Forecast CSV

    </button>
    '''
)


start = js.index(
    '$("datasetSelect").addEventListener("change"'
)

end = js.index(
    "function metricCard", start
)


js = js[:start] + '''
    // MARKETNOVA_ADVANCED_FORECAST_V2

    let mappingBusy = false;
    let mappingReady = false;
    let lastForecast = null;

    function clearForecast() {

        lastForecast = null;

        $("forecastResults").hidden = true;

        $("forecastDownload").disabled = true;
    }

    function updateControls() {

        $("forecastButton").disabled =

            busy ||
            mappingBusy ||
            !mappingReady ||
            !$("datasetSelect").value ||
            !$("forecastDateColumn").value ||
            !$("forecastRevenueColumn").value ||
            $("forecastDateColumn").value ===
                $("forecastRevenueColumn").value ||
            !$("forecastConfirm").checked;

        $("datasetSelect").disabled =
            busy || mappingBusy;

        $("forecastHorizon").disabled = busy;

        $("forecastDateColumn").disabled =
            busy || mappingBusy || !mappingReady;

        $("forecastRevenueColumn").disabled =
            busy || mappingBusy || !mappingReady;

        $("forecastConfirm").disabled =
            busy || mappingBusy || !mappingReady;
    }

    async function inspectColumns() {

        clearForecast();

        mappingReady = false;

        $("forecastConfirm").checked = false;

        const datasetId = $("datasetSelect").value;

        const dateSelect = $("forecastDateColumn");

        const revenueSelect = $("forecastRevenueColumn");

        for (const select of [dateSelect, revenueSelect]) {

            select.replaceChildren(
                new Option("Select column", "")
            );
        }

        if (!datasetId) {

            updateControls();

            return;
        }

        mappingBusy = true;

        updateControls();

        try {

            if (!csrf) {
                throw new Error("Refresh your security token.");
            }

            const data = await request(
                "/api/intelligence/forecast-columns",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrf
                    },

                    body: JSON.stringify({
                        dataset_id: datasetId
                    })
                }
            );

            if (!Array.isArray(data.columns)) {
                throw new Error("Invalid column response.");
            }

            for (const column of data.columns) {

                if (typeof column !== "string") continue;

                dateSelect.appendChild(
                    new Option(column, column)
                );

                revenueSelect.appendChild(
                    new Option(column, column)
                );
            }

            dateSelect.value = data.date_column || "";

            revenueSelect.value = data.revenue_column || "";

            mappingReady = true;

            message(
                "Review and confirm the selected columns."
            );

        } catch (error) {

            message(error.message, true);

        } finally {

            mappingBusy = false;

            updateControls();
        }
    }

    $("datasetSelect").addEventListener(
        "change", inspectColumns
    );

    for (const id of [
        "forecastDateColumn",
        "forecastRevenueColumn",
        "forecastHorizon",
        "forecastConfirm"
    ]) {

        $(id).addEventListener("change", () => {

            clearForecast();

            if (
                id === "forecastDateColumn" ||
                id === "forecastRevenueColumn"
            ) {

                $("forecastConfirm").checked = false;
            }

            updateControls();
        });
    }

    $("forecastDownload").addEventListener("click", () => {

        if (!lastForecast || busy) return;

        const rows = ["Date,Predicted Revenue"];

        for (const item of lastForecast.forecast) {

            if (
                !/^\\\\d{4}-\\\\d{2}-\\\\d{2}$/.test(item.date) ||
                !Number.isFinite(item.predicted_value) ||
                item.predicted_value < 0
            ) {

                message("Invalid export data.", true);

                return;
            }

            rows.push(
                item.date + "," +
                item.predicted_value.toFixed(2)
            );
        }

        const blob = new Blob(
            [rows.join("\\\\r\\\\n")],
            {type: "text/csv;charset=utf-8"}
        );

        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = url;

        link.download = "marketnova_revenue_forecast.csv";

        document.body.appendChild(link);

        link.click();

        link.remove();

        setTimeout(() => URL.revokeObjectURL(url), 1000);
    });

    ''' + js[end:]


js = replace_once(

    js,

    'if (busy) return;',

    'if (busy || mappingBusy || $("forecastButton").disabled) return;'
)


js = replace_once(

    js,

    'busy = true;',

    '''clearForecast();

        busy = true;

        updateControls();'''
)


js = replace_once(

    js,

    'horizon: Number($("forecastHorizon").value)',

    '''horizon: Number($("forecastHorizon").value),

    date_column: $("forecastDateColumn").value,

    revenue_column: $("forecastRevenueColumn").value'''
)


js = replace_once(

    js,

    'await renderForecast(result);',

    '''await renderForecast(result);

        lastForecast = result.prediction;

        $("forecastDownload").disabled = false;'''
)


js = replace_once(

    js,

    'message(error.message, true);\n\n        } finally {\n\n            busy = false;',

    '''clearForecast();

            message(error.message, true);

        } finally {

            busy = false;'''
)


js = replace_once(

    js,

    '''$("forecastButton").disabled =

                !$("datasetSelect").value;''',

    'updateControls();'
)


js = replace_once(

    js,

    '    loadDatasets();',

    '    updateControls();\n    loadDatasets();'
)


backup = Path("instance/backups") / (

    "advanced_forecast_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)

backup.mkdir(parents=True, exist_ok=False)

shutil.copy2(
    html_path,
    backup / html_path.name
)

shutil.copy2(
    js_path,
    backup / js_path.name
)

try:

    html_path.write_text(
        html,
        encoding="utf-8"
    )

    js_path.write_text(
        js,
        encoding="utf-8"
    )

except Exception:

    shutil.copy2(
        backup / html_path.name,
        html_path
    )

    shutil.copy2(
        backup / js_path.name,
        js_path
    )

    raise


print("[PASS] Advanced forecast frontend integrated.")

print("[PASS] Manual column selection added.")

print("[PASS] 60 and 90-day forecasting added.")

print("[PASS] CSV export added.")

print("Backup:", backup)