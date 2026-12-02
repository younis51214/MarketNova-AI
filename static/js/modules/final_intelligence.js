"use strict";

(() => {

    const $ = id => document.getElementById(id);

    const form = $("finalForm");

    if (!form) return;

    const tool = document.body.dataset.tool;

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    )?.content;

    const sample = JSON.parse(
        $("sampleData").textContent
    );

    let busy = false;

    let lastPayload = null;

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

        $("message").textContent = text;

        $("message").className = error ? "error" : "";

        $("message").hidden = false;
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

    function setBusy(value) {

        busy = value;

        form.querySelectorAll("input, button")
            .forEach(node => node.disabled = value);

        $("sampleButton").disabled = value;

        if ($("downloadButton")) {

            $("downloadButton").disabled =
                value || !lastPayload;
        }
    }

    function clearResults() {

        lastPayload = null;

        $("finalResults").hidden = true;

        if ($("downloadButton")) {
            $("downloadButton").disabled = true;
        }
    }

    form.addEventListener("input", clearResults);

    $("sampleButton").addEventListener("click", () => {

        Object.entries(sample).forEach(([key, value]) => {

            form.elements.namedItem(key).value = value;
        });

        clearResults();

        message("Synthetic sample data loaded.");
    });

    form.addEventListener("reset", () => {

        clearResults();

        $("message").hidden = true;
    });

    async function requestAPI(url, payload) {

        if (!csrf) {
            throw new Error("Refresh the page to restore security token.");
        }

        const response = await fetch(url, {

            method: "POST",

            credentials: "same-origin",

            cache: "no-store",

            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrf
            },

            body: JSON.stringify(payload)
        });

        if (response.redirected || response.status === 401) {

            throw new Error("Please log in again.");
        }

        if (!response.ok) {

            let data = {};

            try {
                data = await response.json();
            } catch {}

            throw new Error(
                data.message || "Request failed: " + response.status
            );
        }

        return response;
    }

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

        $("sections").replaceChildren();

        const sections = data.sections || [{

            title: "Strategic Recommendations",

            items: data.recommendations || []
        }];

        sections.forEach(section => {

            const card = element(
                "article", null, "business-item"
            );

            card.appendChild(
                element("h3", section.title)
            );

            const list = element("ul");

            section.items.forEach(item => {

                list.appendChild(
                    element("li", item)
                );
            });

            card.appendChild(list);

            $("sections").appendChild(card);
        });

        $("limitations").replaceChildren();

        data.limitations.forEach(item => {

            $("limitations").appendChild(
                element("li", item)
            );
        });

        $("finalResults").hidden = false;

        const target = $("finalChart");

        if (!window.Plotly) {

            target.textContent =
                "Chart library unavailable. Review numerical results.";

            return;
        }

        try {

            await Plotly.react(

                target,

                [{
                    type: "bar",

                    x: [
                        "Revenue",
                        "Marketing Spend",
                        "Contribution"
                    ],

                    y: [
                        data.metrics["Revenue"],
                        data.metrics["Marketing Spend"],
                        data.metrics["Marketing Contribution"]
                    ],

                    marker: {
                        color: [
                            "#38bdf8",
                            "#8b5cf6",
                            "#22c55e"
                        ]
                    }
                }],

                {
                    paper_bgcolor: "transparent",
                    plot_bgcolor: "transparent",
                    font: {color: "#cbd5e1"},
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

            target.textContent =
                "Chart unavailable. Numerical results remain available.";
        }
    }

    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        const payload = {};

        for (const [key, value] of new FormData(form)) {

            if (!String(value).trim()) {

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

        clearResults();

        setBusy(true);

        message("Generating intelligence...");

        try {

            const response = await requestAPI(
                "/api/final-tools/" + tool,
                payload
            );

            const data = await response.json();

            if (!data.success) {

                throw new Error(
                    data.message || "Analysis failed."
                );
            }

            await render(data);

            lastPayload = {...payload};

            message("Intelligence generated successfully.");

        } catch (error) {

            clearResults();

            message(error.message, true);

        } finally {

            setBusy(false);
        }
    });

    if ($("downloadButton")) {

        $("downloadButton").addEventListener(
            "click",
            async () => {

                if (busy || !lastPayload) return;

                setBusy(true);

                message("Preparing PDF report...");

                try {

                    const response = await requestAPI(
                        "/api/final-tools/report-pdf",
                        lastPayload
                    );

                    if (!response.headers.get("content-type")
                        ?.includes("application/pdf")) {

                        throw new Error(
                            "Invalid report response."
                        );
                    }

                    const blob = await response.blob();

                    const url = URL.createObjectURL(blob);

                    const link = document.createElement("a");

                    link.href = url;

                    link.download =
                        "MarketNova_Business_Report.pdf";

                    document.body.appendChild(link);

                    link.click();

                    link.remove();

                    setTimeout(
                        () => URL.revokeObjectURL(url),
                        1000
                    );

                    message("PDF report prepared for download.");

                } catch (error) {

                    message(error.message, true);

                } finally {

                    setBusy(false);
                }
            }
        );
    }

})();