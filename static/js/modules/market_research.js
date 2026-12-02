"use strict";

(() => {

    const $ = id => document.getElementById(id);

    const form = $("researchForm");

    const tool = document.body.dataset.tool;

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    )?.content;

    const sample = JSON.parse(
        $("sampleData").textContent
    );

    let busy = false;

    function element(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined && text !== null) {
            node.textContent = String(text);
        }

        if (className) {
            node.className = className;
        }

        return node;
    }

    function format(value) {

        if (typeof value !== "number" ||
            !Number.isFinite(value)) {
            return "Unavailable";
        }

        return value.toLocaleString("en-US", {
            maximumFractionDigits: 4
        });
    }

    function message(text, error = false) {

        $("message").textContent = text;

        $("message").className = error ? "error" : "";

        $("message").hidden = false;
    }

    function setBusy(value) {

        busy = value;

        form.querySelectorAll("input, button")
            .forEach(node => node.disabled = value);

        $("sampleButton").disabled = value;

        $("analyzeButton").textContent = value
            ? "Analyzing Performance..."
            : "Generate Intelligence";
    }

    $("sampleButton").addEventListener("click", () => {

        Object.entries(sample).forEach(([key, value]) => {

            const input = form.elements.namedItem(key);

            if (input) input.value = value;
        });

        $("researchResults").hidden = true;

        message("Synthetic sample data loaded.");
    });

    form.addEventListener("reset", () => {

        $("researchResults").hidden = true;

        $("message").hidden = true;

        if (window.Plotly) {

            Plotly.purge($("researchChart"));
        }
    });

    async function render(data) {

        const metrics = $("researchMetrics");

        metrics.replaceChildren();

        Object.entries(data.metrics).forEach(([key, value]) => {

            const card = element(
                "article",
                null,
                "metric-card"
            );

            card.append(

                element("span", key),

                element("strong", format(value))

            );

            metrics.appendChild(card);
        });

        $("recommendations").replaceChildren();

        data.recommendations.forEach((text, index) => {

            const card = element(
                "article",
                null,
                "business-item"
            );

            card.append(

                element("h3", "Recommendation " + (index + 1)),

                element("p", text)

            );

            $("recommendations").appendChild(card);
        });

        $("limitations").replaceChildren();

        data.limitations.forEach(note => {

            $("limitations").appendChild(
                element("li", note)
            );
        });

        $("researchResults").hidden = false;

        const chart = $("researchChart");

        if (!window.Plotly) {

            chart.textContent =
                "Chart library unavailable. Numerical results remain available.";

            return;
        }

        const trace = tool === "competitor-intelligence"

            ? {
                type: "bar",
                x: data.chart.labels,
                y: data.chart.values,
                marker: {
                    color: ["#38bdf8", "#8b5cf6"]
                }
            }

            : {
                type: "pie",
                hole: 0.5,
                labels: data.chart.labels,
                values: data.chart.values,
                marker: {
                    colors: ["#38bdf8", "#8b5cf6"]
                }
            };

        try {

            await Plotly.react(

                chart,

                [trace],

                {
                    title: data.chart.title,
                    paper_bgcolor: "transparent",
                    plot_bgcolor: "transparent",
                    font: {color: "#cbd5e1"},
                    height: 380,
                    autosize: true,
                    margin: {
                        t: 60,
                        b: 60,
                        l: 70,
                        r: 20
                    }
                },

                {
                    responsive: true,
                    displaylogo: false
                }

            );

        } catch {

            Plotly.purge(chart);

            chart.textContent =
                "Chart unavailable. Review numerical results.";
        }
    }

    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        if (!csrf) {

            message("Refresh the page to restore security token.", true);

            return;
        }

        const payload = {};

        for (const [key, value] of new FormData(form)) {

            if (String(value).trim() === "") {

                message("Complete all required fields.", true);

                return;
            }

            const numeric = Number(value);

            if (!Number.isFinite(numeric)) {

                message("Enter valid numeric values.", true);

                return;
            }

            payload[key] = numeric;
        }

        setBusy(true);

        $("researchResults").hidden = true;

        message("Generating market intelligence...");

        try {

            const response = await fetch(

                "/api/market-research/" + tool,

                {
                    method: "POST",
                    credentials: "same-origin",
                    cache: "no-store",

                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrf,
                        "Accept": "application/json"
                    },

                    body: JSON.stringify(payload)
                }
            );

            if (response.redirected || response.status === 401) {

                throw new Error("Please log in again.");
            }

            if (!response.headers.get("content-type")
                ?.includes("application/json")) {

                throw new Error("Unexpected server response.");
            }

            const data = await response.json();

            if (!response.ok || !data.success) {

                throw new Error(
                    data.message || "Analysis failed."
                );
            }

            await render(data);

            message("Intelligence analysis completed successfully.");

        } catch (error) {

            $("researchResults").hidden = true;

            message(error.message, true);

        } finally {

            setBusy(false);
        }
    });

})();