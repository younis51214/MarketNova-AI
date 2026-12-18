
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    let report = null;
    let horizon = 90;

    const country = $("country");

    try {

        const names = new Intl.DisplayNames(
            ["en"],
            {type: "region"}
        );

        const options = Array.from(country.options);

        options.forEach(option => {
            option.textContent = names.of(option.value);
        });

        options.sort((a, b) =>
            a.textContent.localeCompare(b.textContent)
        );

        country.replaceChildren(...options);
        country.value = "PK";

    } catch (_) {
        // Country codes remain usable.
    }

    function element(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) {
            node.textContent = text;
        }

        if (className) {
            node.className = className;
        }

        return node;
    }

    function status(message, error = false) {

        $("status").textContent = message;

        $("status").classList.toggle("error", error);
    }

    function renderChart() {

        const change = Number($("change").value);

        $("changeValue").textContent = `${change}%`;

        const periods = [];

        for (let day = 0; day <= horizon; day += 15) {
            periods.push(day);
        }

        const scenario = rate => periods.map(day =>
            Number(
                (100 * Math.pow(1 + rate / 100, day / 30))
                    .toFixed(1)
            )
        );

        const conservative = scenario(change - 5);
        const baseline = scenario(change);
        const optimistic = scenario(change + 5);

        $("chartNote").textContent =
            `Day ${horizon} assumed demand index: ` +
            `Conservative ${conservative.at(-1)}, ` +
            `Baseline ${baseline.at(-1)}, ` +
            `Optimistic ${optimistic.at(-1)}. ` +
            "Scenario bands use +/-5 percentage points per month, " +
            "not statistical confidence intervals.";

        if (!window.Plotly) {

            $("demandChart").textContent =
                "Chart library unavailable. Scenario results are shown below.";

            return;
        }

        const trace = (name, values, color) => ({
            x: periods,
            y: values,
            name,
            type: "scatter",
            mode: "lines+markers",
            line: {color, width: 3}
        });

        Plotly.react(

            $("demandChart"),

            [
                trace("Conservative", conservative, "#f59e0b"),
                trace("Baseline", baseline, "#38bdf8"),
                trace("Optimistic", optimistic, "#34d399")
            ],

            {
                paper_bgcolor: "transparent",
                plot_bgcolor: "transparent",
                font: {color: "#b5c5dd"},
                height: 320,
                margin: {l: 48, r: 12, t: 15, b: 55},
                xaxis: {
                    title: "Days",
                    gridcolor: "#27374b"
                },
                yaxis: {
                    title: "Demand index",
                    gridcolor: "#27374b"
                },
                legend: {
                    orientation: "h",
                    y: -0.25
                }
            },

            {
                responsive: true,
                displayModeBar: false
            }
        );
    }

    function renderPhase(day) {

        const phase = report.roadmap[String(day)];

        if (!phase) return;

        $("phaseGoal").textContent = phase.goal;

        const list = $("phaseActions");

        list.replaceChildren();

        phase.actions.forEach(action => {
            list.append(element("li", action));
        });

        $("phaseCheckpoint").textContent = phase.checkpoint;

        $("phaseTabs").querySelectorAll("button")
            .forEach(button => {

                const active = button.dataset.day === String(day);

                button.classList.toggle("active", active);

                button.setAttribute(
                    "aria-pressed",
                    String(active)
                );
            });
    }

    function render(data) {

        report = data.report;
        horizon = data.context.horizon;

        $("results").hidden = false;

        $("reportContext").textContent =
            `${data.context.business} | ` +
            `${data.context.country} | ` +
            `${data.context.currency} | ` +
            `${horizon} days`;

        $("demand").textContent = report.demand;
        $("research").textContent = report.research;
        $("summary").textContent = report.summary;
        $("opportunity").textContent =
            report.opportunity || "Further evidence required.";

        $("model").textContent =
            `Model: ${report.model} | ${data.generated_at}`;

        $("limitations").textContent = report.limitations;

        const signals = $("signals");

        signals.replaceChildren();

        report.signals.forEach(signal => {

            const card = element("article", undefined, "signal");

            card.append(
                element(
                    "span",
                    signal.status,
                    "pill " + signal.status.toLowerCase()
                ),
                element("h3", signal.name),
                element("p", signal.reason)
            );

            signals.append(card);
        });

        if (!signals.children.length) {
            signals.append(element(
                "p", "Insufficient evidence to classify market signals."
            ));
        }

        const tabs = $("phaseTabs");

        tabs.replaceChildren();

        [30, 60, 90].filter(day => day <= horizon).forEach(day => {

            const button = element(
                "button",
                `Days ${day - 29}-${day}`
            );

            button.type = "button";
            button.dataset.day = String(day);

            button.addEventListener("click", () => renderPhase(day));

            tabs.append(button);
        });

        renderPhase(30);

        const risks = $("risks");

        risks.replaceChildren();

        report.risks.forEach(risk => {

            const card = element("article");

            card.append(
                element(
                    "span",
                    risk.level,
                    "pill " + risk.level.toLowerCase()
                ),
                element("h3", risk.name),
                element("strong", "Early warning signal"),
                element("p", risk.signal),
                element("strong", "Preventive action"),
                element("p", risk.action)
            );

            risks.append(card);
        });

        if (!risks.children.length) {
            risks.append(element(
                "p", "No sufficiently supported risk indicators returned."
            ));
        }

        const sources = $("sources");

        sources.replaceChildren();

        report.sources.forEach(source => {

            const card = element("article", undefined, "source");

            card.append(
                element("strong", source.title || "Reported source"),
                element("p", source.date),
                element("p", source.url, "source-url"),
                element("p", source.evidence)
            );

            sources.append(card);
        });

        if (!sources.children.length) {
            sources.append(element(
                "p",
                "No current market sources were returned. " +
                "Treat this report as general guidance."
            ));
        }

        $("change").value = "0";

        renderChart();

        $("results").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    $("change").addEventListener("input", renderChart);

    $("radarForm").addEventListener("submit", async event => {

        event.preventDefault();

        const button = $("generateButton");

        if (button.disabled) return;

        button.disabled = true;

        $("results").hidden = true;

        status(
            $("liveResearch").checked
                ? "Researching market signals and building your roadmap..."
                : "Analyzing your market and preparing your roadmap..."
        );

        try {

            const response = await fetch(

                "/api/intelligence/market-radar",

                {
                    method: "POST",
                    credentials: "same-origin",

                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": document.querySelector(
                            'meta[name="csrf-token"]'
                        ).content
                    },

                    body: JSON.stringify({
                        business: $("business").value.trim(),
                        country: $("country").value,
                        currency: $("currency").value,
                        horizon: Number($("horizon").value),
                        live: $("liveResearch").checked
                    })
                }
            );

            const data = await response.json().catch(() => ({}));

            if (!response.ok || !data.success) {
                throw new Error(
                    data.message ||
                    "Analysis unavailable. Refresh the page and try again."
                );
            }

            render(data);

            status("Market intelligence report generated successfully.");

        } catch (error) {

            status(error.message, true);

        } finally {

            button.disabled = false;
        }

    });

});
