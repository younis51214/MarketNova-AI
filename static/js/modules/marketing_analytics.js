/* MARKETNOVA AI - LIVE MARKETING INTELLIGENCE */

"use strict";

(() => {

    const $ = id => document.getElementById(id);

    const form = $("analyticsForm");

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    )?.content;

    let busy = false;

    let sampleLoaded = false;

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

        if (className) {

            node.className = className;

        }

        return node;

    }

    function message(text, error = false) {

        const node = $("message");

        node.textContent = text;

        node.className = error ? "error" : "";

        node.hidden = false;

    }

    function setBusy(value) {

        busy = value;

        form.querySelectorAll("input, button")
            .forEach(node => {

                node.disabled = value;

            });

        $("sampleButton").disabled = value;

        $("analyzeButton").textContent = value

            ? "Analyzing Marketing Data..."

            : "Generate Intelligence";

    }

    async function checkStatus() {

        try {

            const response = await fetch(

                "/api/intelligence/status",

                {

                    credentials: "same-origin",

                    cache: "no-store"

                }

            );

            if (!response.ok || response.redirected) {

                throw new Error("Engine unavailable.");

            }

            const data = await response.json();

            if (data.status !== "online") {

                throw new Error("Engine unavailable.");

            }

            $("engineStatus").textContent =

                "Intelligence Engine Online";

            $("engineStatus").classList.add("online");

        } catch {

            $("engineStatus").textContent =

                "Engine status unavailable";

        }

    }

    $("sampleButton").addEventListener("click", () => {

        const sample = {

            revenue: 25000,

            marketing_spend: 5000,

            impressions: 100000,

            clicks: 4500,

            conversions: 350,

            customers: 300

        };

        Object.entries(sample).forEach(([key, value]) => {

            form.elements.namedItem(key).value = value;

        });

        sampleLoaded = true;

        message("Synthetic sample data loaded.");

    });

    form.addEventListener("input", () => {

        sampleLoaded = false;

    });

    form.addEventListener("reset", () => {

        sampleLoaded = false;

        $("results").hidden = true;

        $("message").hidden = true;

        if (window.Plotly) {

            Plotly.purge($("performanceChart"));

        }

    });

    function renderMetrics(metrics) {

        const grid = $("metricsGrid");

        grid.replaceChildren();

        const fields = [

            ["Revenue", "revenue", ""],

            ["Marketing Spend", "marketing_spend", ""],

            ["Marketing Contribution",
             "marketing_contribution", ""],

            ["ROAS", "roas", "x"],

            ["Marketing ROI", "marketing_roi", "%"],

            ["Click-through Rate", "ctr", "%"],

            ["Conversion Rate", "conversion_rate", "%"],

            ["Customer Acquisition Cost", "cac", ""],

            ["Cost Per Click", "cpc", ""],

            ["Cost Per Acquisition", "cpa", ""],

            ["Total Conversions", "conversions", ""],

            ["Contribution Margin",
             "marketing_contribution_margin", "%"]

        ];

        fields.forEach(([label, key, suffix]) => {

            const card = element(

                "article",

                null,

                "metric-card"

            );

            const value = metrics[key];

            card.append(

                element("span", label),

                element(

                    "strong",

                    typeof value === "number" &&
                    Number.isFinite(value)

                        ? number(value) + suffix

                        : "Unavailable"

                )

            );

            grid.appendChild(card);

        });

    }

    function renderHealth(health) {

        const score = health.score;

        const available = typeof score === "number" &&
            Number.isFinite(score);

        $("healthScore").textContent =

            available ? number(score) : "--";

        $("healthStatus").textContent =

            health.status || "Unavailable";

        $("healthCoverage").textContent =

            "Benchmark coverage: " +
            number(health.coverage) + "%";

        $("healthGauge").style.setProperty(

            "--score",

            (available

                ? Math.min(100, Math.max(0, score))

                : 0) + "%"

        );

        const container = $("healthComponents");

        container.replaceChildren();

        (health.components || []).forEach(component => {

            const card = element("div", null, "component");

            const label = component.metric.replace(/_/g, " ");

            card.appendChild(

                element(

                    "span",

                    label + ": " + number(component.score) + "/100"

                )

            );

            const progress = element("progress");

            progress.max = 100;

            progress.value = Math.min(

                100,

                Math.max(0, component.score)

            );

            progress.setAttribute("aria-label", label);

            card.appendChild(progress);

            container.appendChild(card);

        });

    }

    async function renderChart(metrics) {

        const chart = $("performanceChart");

        if (!window.Plotly) {

            chart.textContent = "Chart library unavailable.";

            return;

        }

        const fields = [

            ["Revenue", metrics.revenue],

            ["Spend", metrics.marketing_spend],

            ["Contribution", metrics.marketing_contribution]

        ].filter(([, value]) =>

            typeof value === "number" &&
            Number.isFinite(value)

        );

        Plotly.purge(chart);

        if (!fields.length) {

            chart.textContent = "Insufficient financial data.";

            return;

        }

        await Plotly.newPlot(

            chart,

            [{

                type: "bar",

                x: fields.map(item => item[0]),

                y: fields.map(item => item[1]),

                marker: {

                    color: fields.map(item =>

                        item[0] === "Revenue" ? "#38bdf8" :

                        item[0] === "Spend" ? "#8b5cf6" :

                        item[1] < 0 ? "#f87171" : "#22c55e"

                    )

                }

            }],

            {

                height: 340,

                autosize: true,

                paper_bgcolor: "transparent",

                plot_bgcolor: "transparent",

                font: { color: "#cbd5e1" },

                margin: { l: 70, r: 20, t: 25, b: 65 },

                yaxis: {

                    gridcolor: "#25334b",

                    title: { text: "Input currency" }

                }

            },

            {

                responsive: true,

                displaylogo: false

            }

        );

    }

    function renderRecommendations(items) {

        const container = $("recommendations");

        container.replaceChildren();

        if (!items.length) {

            container.appendChild(

                element(

                    "p",

                    "No issues flagged by the current recommendation rules."

                )

            );

            return;

        }

        items.forEach(item => {

            const priority = ["high", "medium", "low"]

                .includes(item.priority)

                ? item.priority : "medium";

            const card = element(

                "article",

                null,

                "recommendation " + priority

            );

            card.append(

                element("small", priority.toUpperCase()),

                element("h3", item.title),

                element("p", item.recommendation)

            );

            container.appendChild(card);

        });

    }

    async function renderResults(data, payload) {

        $("results").hidden = false;

        const generated = new Date(data.generated_at);

        $("analysisTime").textContent =

            (sampleLoaded ? "Sample analysis | " : "") +

            (Number.isNaN(generated.getTime())

                ? "Analysis completed"

                : generated.toLocaleString());

        renderMetrics(data.metrics || {});

        renderHealth(data.health || {});

        renderRecommendations(data.recommendations || []);

        try {
            window.MarketNovaMarketingAI?.render(data, payload);
        } catch (error) {
            console.warn("Optional marketing insights unavailable.");
        }

        const limitations = $("limitations");

        limitations.replaceChildren();

        (data.limitations || []).forEach(note => {

            limitations.appendChild(

                element("li", note)

            );

        });

        try {

            await renderChart(data.metrics || {});

        } catch {

            $("performanceChart").textContent =

                "Analysis completed, but chart rendering failed.";

        }

        $("results").scrollIntoView({

            behavior: "smooth",

            block: "start"

        });

    }

    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        if (!csrf) {

            message("Security token missing. Refresh the page.", true);

            return;

        }

        const payload = {};

        for (const [key, value] of new FormData(form)) {

            if (String(value).trim() === "") continue;

            const numeric = Number(value);

            if (!Number.isFinite(numeric) || numeric < 0) {

                message("Enter valid marketing figures.", true);

                return;

            }

            payload[key] = numeric;

        }

        if (!Object.keys(payload).length) {

            message("Enter at least one marketing metric.", true);

            return;

        }

        $("results").hidden = true;

        setBusy(true);

        message("Generating marketing intelligence...");

        try {

            const response = await fetch(

                "/api/intelligence/analyze",

                {

                    method: "POST",

                    credentials: "same-origin",

                    cache: "no-store",

                    headers: {

                        "Content-Type": "application/json",

                        "Accept": "application/json",

                        "X-CSRFToken": csrf

                    },

                    body: JSON.stringify(payload)

                }

            );

            if (response.redirected || response.status === 401) {

                throw new Error("Please log in again.");

            }

            if (!response.headers.get("content-type")

                ?.includes("application/json")) {

                throw new Error(

                    "Unexpected server response. Refresh and try again."

                );

            }

            const data = await response.json();

            if (!response.ok || !data.success) {

                throw new Error(

                    data.message || "Analysis failed."

                );

            }

            await renderResults(data, payload);

            message("Marketing intelligence generated successfully.");

        } catch (error) {

            message(error.message, true);

        } finally {

            setBusy(false);

        }

    });

    checkStatus();

})();