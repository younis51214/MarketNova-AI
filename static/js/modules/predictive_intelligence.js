/* MARKETNOVA AI - PREDICTIVE DASHBOARD */

"use strict";

(() => {

    const $ = id => document.getElementById(id);

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    )?.content;

    let busy = false;

    const number = value => {

        if (typeof value !== "number" ||
            !Number.isFinite(value)) {

            return "Unavailable";

        }

        return new Intl.NumberFormat("en-US", {

            maximumFractionDigits: 2

        }).format(value);

    };

    function element(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined && text !== null) {

            node.textContent = String(text);

        }

        if (className) node.className = className;

        return node;

    }

    function message(text, error = false) {

        $("message").textContent = text;

        $("message").className = error ? "error" : "";

        $("message").hidden = false;

    }

    async function request(url, options = {}) {

        const response = await fetch(url, {

            credentials: "same-origin",

            cache: "no-store",

            ...options

        });

        if (response.redirected || response.status === 401) {

            throw new Error("Please log in again.");

        }

        if (!response.headers.get("content-type")
            ?.includes("application/json")) {

            throw new Error("Unexpected server response.");

        }

        const data = await response.json();

        if (!response.ok || data.success === false) {

            throw new Error(
                data.message || "Request failed."
            );

        }

        return data;

    }

    async function loadDatasets() {

        const select = $("datasetSelect");

        select.replaceChildren();

        select.appendChild(
            new Option("Select a dataset", "")
        );

        try {

            const data = await request("/api/datasets");

            const datasets = Array.isArray(data.datasets)

                ? data.datasets

                : data.data?.datasets;

            if (!Array.isArray(datasets)) {

                throw new Error(
                    "Dataset response format unavailable."
                );

            }

            datasets.forEach(dataset => {

                const id = dataset.public_id;

                if (typeof id !== "string") return;

                const name = dataset.dataset_name ||
                    dataset.original_filename ||
                    "Dataset";

                select.appendChild(
                    new Option(name, id)
                );

            });

            if (select.options.length === 1) {

                message(
                    "Upload a dataset before generating a forecast."
                );

            }

        } catch (error) {

            message(error.message, true);

        }

    }

    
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


    // MARKETNOVA_FORECAST_EXPORT_V3

    function buildForecastCSV(prediction) {

        if (
            !prediction ||
            prediction.status !== "completed" ||
            !Array.isArray(prediction.forecast)
        ) {

            throw new Error(
                "No completed forecast available."
            );
        }

        const allowedHorizons = [7, 14, 30, 60, 90];

        if (
            !allowedHorizons.includes(prediction.horizon_days) ||
            prediction.forecast.length !== prediction.horizon_days
        ) {

            throw new Error(
                "Invalid forecast duration."
            );
        }

        const rows = ["Date,Predicted Revenue"];

        let previousDate = null;

        for (const item of prediction.forecast) {

            if (
                !item ||
                typeof item.date !== "string" ||
                !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(item.date) ||
                !Number.isFinite(item.predicted_value) ||
                item.predicted_value < 0 ||
                item.predicted_value >= 1e21
            ) {

                throw new Error(
                    "Invalid forecast export data."
                );
            }

            const date = new Date(
                item.date + "T00:00:00Z"
            );

            if (
                Number.isNaN(date.getTime()) ||
                date.toISOString().slice(0, 10) !== item.date
            ) {

                throw new Error(
                    "Invalid forecast date."
                );
            }

            if (
                previousDate !== null &&
                date.getTime() - previousDate !== 86400000
            ) {

                throw new Error(
                    "Forecast dates must be consecutive."
                );
            }

            previousDate = date.getTime();

            rows.push(
                item.date + "," +
                item.predicted_value.toFixed(2)
            );
        }

        const newline = String.fromCharCode(13, 10);

        return rows.join(newline) + newline;
    }


    $("forecastDownload").addEventListener("click", () => {

        if (!lastForecast || busy) return;

        try {

            const csv = buildForecastCSV(lastForecast);

            const blob = new Blob(
                [csv],
                {type: "text/csv;charset=utf-8"}
            );

            const url = URL.createObjectURL(blob);

            const link = document.createElement("a");

            link.href = url;

            link.download =
                "marketnova_revenue_forecast_" +
                lastForecast.horizon_days +
                "_days.csv";

            document.body.appendChild(link);

            try {

                link.click();

            } finally {

                link.remove();

                setTimeout(
                    () => URL.revokeObjectURL(url),
                    1000
                );
            }

            message("Forecast CSV download requested.");

        } catch (error) {

            message(error.message, true);
        }
    });

    function metricCard(label, value) {

        const card = element(
            "article", null, "metric-card"
        );

        card.append(

            element("span", label),

            element("strong", value)

        );

        return card;

    }

    async function renderForecast(data) {

        const prediction = data.prediction;

        const trend = data.trend || {};

        if (prediction.status !== "completed") {

            throw new Error(

                prediction.message ||

                "Insufficient historical data for forecasting."

            );

        }

        $("forecastResults").hidden = false;

        $("forecastMetrics").replaceChildren(

            metricCard(

                "Predicted Revenue",

                number(prediction.predicted_total)

            ),

            metricCard(

                "Forecast Period",

                prediction.horizon_days + " Days"

            ),

            metricCard(

                "Historical Days",

                number(prediction.historical_days)

            ),

            metricCard(

                "Revenue Trend",

                trend.direction || "Unavailable"

            )

        );

        $("modelPerformance").replaceChildren(

            element("p",

                "Model: " + prediction.model

            ),

            element("p",

                "Validation MAE: " +

                number(prediction.validation_mae)

            ),

            element("p",

                "Baseline MAE: " +

                number(prediction.baseline_mae)

            ),

            element("p",

                prediction.outperforms_baseline

                    ? "Model outperformed the baseline on validation data."

                    : "Model did not outperform the baseline. Interpret forecasts cautiously."

            ),

            element("p",

                "Historical date coverage: " +

                number(prediction.date_coverage) + "%"

            )

        );

        $("trendInformation").replaceChildren(

            element("p",

                "Trend: " +

                (trend.direction || "Unavailable")

            ),

            element("p",

                "Recent 7-day revenue: " +

                number(trend.recent_7_days)

            ),

            element("p",

                "Previous 7-day revenue: " +

                number(trend.previous_7_days)

            ),

            element("p",

                "Revenue change: " +

                (typeof trend.growth_percentage === "number"

                    ? number(trend.growth_percentage) + "%"

                    : "Unavailable")

            )

        );

        const table = $("forecastTable");

        table.replaceChildren();

        prediction.forecast.forEach(item => {

            const row = element("tr");

            row.append(

                element("td", item.date),

                element("td", number(item.predicted_value))

            );

            table.appendChild(row);

        });

        $("forecastLimitations").replaceChildren();

        (prediction.limitations || []).forEach(note => {

            $("forecastLimitations").appendChild(

                element("li", note)

            );

        });

        $("forecastLimitations").appendChild(

            element("li", data.currency_note)

        );

        const chart = $("forecastChart");

        if (!window.Plotly) {

            chart.textContent = "Chart library unavailable.";

            return;

        }

        const historical = prediction.historical;

        const forecast = prediction.forecast;

        Plotly.purge(chart);

        try {

            await Plotly.newPlot(

                chart,

                [

                    {

                        name: "Historical Revenue",

                        type: "scatter",

                        mode: "lines",

                        x: historical.map(item => item.date),

                        y: historical.map(item => item.actual_value),

                        line: {

                            color: "#38bdf8",

                            width: 3

                        }

                    },

                    {

                        name: "Predicted Revenue",

                        type: "scatter",

                        mode: "lines",

                        x: forecast.map(item => item.date),

                        y: forecast.map(item => item.predicted_value),

                        line: {

                            color: "#a78bfa",

                            width: 3,

                            dash: "dash"

                        }

                    }

                ],

                {

                    autosize: true,

                    height: 420,

                    paper_bgcolor: "transparent",

                    plot_bgcolor: "transparent",

                    font: { color: "#cbd5e1" },

                    margin: { l: 70, r: 25, t: 25, b: 80 },

                    xaxis: {

                        type: "date",

                        gridcolor: "#25334b"

                    },

                    yaxis: {

                        title: { text: "Revenue" },

                        gridcolor: "#25334b"

                    },

                    legend: {

                        orientation: "h",

                        y: -0.25

                    }

                },

                {

                    responsive: true,

                    displaylogo: false

                }

            );

        } catch {

            chart.textContent =

                "Forecast completed, but chart rendering failed.";

        }

    }

    $("forecastForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy || mappingBusy || $("forecastButton").disabled) return;

        if (!csrf) {

            message("Refresh the page to restore security token.", true);

            return;

        }

        const datasetId = $("datasetSelect").value;

        if (!datasetId) return;

        clearForecast();

        busy = true;

        updateControls();

        $("forecastButton").disabled = true;

        $("datasetSelect").disabled = true;

        $("forecastHorizon").disabled = true;

        $("forecastResults").hidden = true;

        message("Generating revenue forecast...");

        try {

            const result = await request(

                "/api/intelligence/forecast",

                {

                    method: "POST",

                    headers: {

                        "Content-Type": "application/json",

                        "X-CSRFToken": csrf

                    },

                    body: JSON.stringify({

                        dataset_id: datasetId,

                        horizon: Number($("forecastHorizon").value),

    date_column: $("forecastDateColumn").value,

    revenue_column: $("forecastRevenueColumn").value

                    })

                }

            );

            await renderForecast(result);

        lastForecast = result.prediction;

        $("forecastDownload").disabled = false;

            message("Revenue forecast generated successfully.");

        } catch (error) {

            clearForecast();

            message(error.message, true);

        } finally {

            busy = false;

            $("datasetSelect").disabled = false;

            $("forecastHorizon").disabled = false;

            updateControls();

        }

    });

    updateControls();
    loadDatasets();

})();