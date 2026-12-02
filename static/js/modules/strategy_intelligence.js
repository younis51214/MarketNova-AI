"use strict";

(() => {

    const $ = id => document.getElementById(id);

    const form = $("strategyForm");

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

        if (className) node.className = className;

        return node;
    }

    function format(value) {

        if (value === null || value === undefined) {
            return "Unavailable";
        }

        if (typeof value === "number") {

            return Number.isFinite(value)

                ? value.toLocaleString("en-US", {
                    maximumFractionDigits: 4
                })

                : "Unavailable";
        }

        return String(value);
    }

    function message(text, error = false) {

        $("message").textContent = text;

        $("message").className = error ? "error" : "";

        $("message").hidden = false;
    }

    function setBusy(value) {

        busy = value;

        form.querySelectorAll("input, select, button")
            .forEach(node => node.disabled = value);

        $("sampleButton").disabled = value;

        $("generateButton").textContent = value
            ? "Generating Intelligence..."
            : "Generate Intelligence";
    }

    $("sampleButton").addEventListener("click", () => {

        Object.entries(sample).forEach(([key, value]) => {

            const input = form.elements.namedItem(key);

            if (input) input.value = value;
        });

        $("strategyResults").hidden = true;

        message("Synthetic sample data loaded.");
    });

    form.addEventListener("reset", () => {

        $("strategyResults").hidden = true;

        $("message").hidden = true;

        $("generatedContent").textContent = "";

        if (window.Plotly) {
            Plotly.purge($("strategyChart"));
        }
    });

    $("copyButton").addEventListener("click", async () => {

        try {

            await navigator.clipboard.writeText(
                $("generatedContent").textContent
            );

            message("Content copied successfully.");

        } catch {

            message(
                "Clipboard unavailable. Select and copy the content manually.",
                true
            );
        }
    });

    async function render(data) {

        $("metrics").replaceChildren();

        Object.entries(data.metrics).forEach(([key, value]) => {

            const card = element(
                "article", null, "metric-card"
            );

            card.append(

                element("span", key),

                element("strong", format(value))

            );

            $("metrics").appendChild(card);
        });

        $("contentPanel").hidden = !data.content;

        $("generatedContent").textContent =
            data.content || "";

        $("findingsPanel").hidden =
            !Array.isArray(data.findings);

        $("findings").replaceChildren();

        if (Array.isArray(data.findings)) {

            if (!data.findings.length) {

                $("findings").appendChild(
                    element(
                        "p",
                        "No configured warning conditions detected."
                    )
                );
            }

            data.findings.forEach(item => {

                const severity = [
                    "Critical", "High", "Medium"
                ].includes(item.severity)
                    ? item.severity.toLowerCase()
                    : "";

                const card = element(
                    "article",
                    null,
                    "business-item " + severity
                );

                card.append(

                    element(
                        "span",
                        item.severity,
                        "business-severity"
                    ),

                    element("h3", item.title),

                    element("p", item.action)

                );

                $("findings").appendChild(card);
            });
        }

        $("recommendations").replaceChildren();

        data.recommendations.forEach(text => {

            $("recommendations").appendChild(
                element("p", text, "business-item")
            );
        });

        $("limitations").replaceChildren();

        data.limitations.forEach(text => {

            $("limitations").appendChild(
                element("li", text)
            );
        });

        $("strategyResults").hidden = false;

        $("chartPanel").hidden = !data.chart;

        if (!data.chart) return;

        const target = $("strategyChart");

        if (!window.Plotly) {

            target.textContent =
                "Chart library unavailable. Review numerical results.";

            return;
        }

        const traces = [{

            type: "bar",

            name: "Revenue",

            x: data.chart.labels,

            y: data.chart.revenue,

            marker: {color: "#38bdf8"}

        }];

        if (data.chart.spend) {

            traces.push({

                type: "bar",

                name: "Marketing Spend",

                x: data.chart.labels,

                y: data.chart.spend,

                marker: {color: "#8b5cf6"}

            });
        }

        try {

            await Plotly.react(

                target,

                traces,

                {
                    paper_bgcolor: "transparent",
                    plot_bgcolor: "transparent",
                    font: {color: "#cbd5e1"},
                    barmode: "group",
                    height: 380,
                    margin: {
                        t: 30,
                        b: 80,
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

            Plotly.purge(target);

            target.textContent =
                "Chart unavailable. Numerical results remain available.";
        }
    }

    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        if (!csrf) {

            message(
                "Refresh the page to restore the security token.",
                true
            );

            return;
        }

        const payload = {};

        for (const [key, value] of new FormData(form)) {

            const text = String(value).trim();

            if (!text) {

                message("Complete all required fields.", true);

                return;
            }

            if (tool === "content-studio") {

                payload[key] = text;

            } else {

                const numeric = Number(text);

                if (!Number.isFinite(numeric)) {

                    message("Enter valid numbers.", true);

                    return;
                }

                payload[key] = numeric;
            }
        }

        setBusy(true);

        $("strategyResults").hidden = true;

        message("Processing intelligence request...");

        try {

            const response = await fetch(

                "/api/strategy/" + tool,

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
                    data.message || "Request failed."
                );
            }

            await render(data);

            message("Intelligence generated successfully.");

        } catch (error) {

            $("strategyResults").hidden = true;

            message(error.message, true);

        } finally {

            setBusy(false);
        }
    });

})();