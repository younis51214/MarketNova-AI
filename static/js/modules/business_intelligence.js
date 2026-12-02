"use strict";

(() => {

    const $ = id => document.getElementById(id);

    const form = $("businessForm");

    const tool = document.body.dataset.tool;

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    )?.content;

    let busy = false;

    function element(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== null && text !== undefined) {
            node.textContent = String(text);
        }

        if (className) node.className = className;

        return node;
    }

    function format(value) {

        if (typeof value !== "number" ||
            !Number.isFinite(value)) {
            return "Unavailable";
        }

        return value.toLocaleString("en-US", {
            maximumFractionDigits: 2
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
            : "Analyze Performance";
    }

    function metric(label, value) {

        const card = element("article", null, "metric-card");

        card.append(
            element("span", label),
            element("strong", value)
        );

        return card;
    }

    $("sampleButton").addEventListener("click", () => {

        const sample = tool === "business-health"
            ? {
                revenue: 25000,
                marketing_spend: 5000,
                impressions: 100000,
                clicks: 4500,
                conversions: 350,
                customers: 300
            }
            : {
                revenue: 7500,
                marketing_spend: 10000,
                impressions: 100000,
                clicks: 1800,
                conversions: 45,
                customers: 30
            };

        Object.entries(sample).forEach(([key, value]) => {
            form.elements.namedItem(key).value = value;
        });

        $("businessResults").hidden = true;

        message("Synthetic sample data loaded.");
    });

    form.addEventListener("reset", () => {

        $("businessResults").hidden = true;
        $("message").hidden = true;
    });

    function renderHealth(data) {

        $("businessSummary").replaceChildren(

            metric("Health Score", format(data.score) + " / 100"),

            metric("Performance Status", data.status),

            metric("Data Coverage", format(data.coverage) + "%"),

            metric("Indicators Evaluated", data.components.length)

        );

        const details = $("businessDetails");

        details.replaceChildren();

        data.components.forEach(item => {

            const card = element("article", null, "business-item");

            const progress = element("progress");

            progress.max = 100;

            progress.value = Math.max(
                0,
                Math.min(100, item.score)
            );

            progress.setAttribute("aria-label", item.label);

            card.append(

                element("h3", item.label),

                element("p", "Score: " + format(item.score) + "/100"),

                progress,

                element(
                    "p",
                    "Actual: " + format(item.value) +
                    " | Benchmark: " + format(item.target)
                )

            );

            details.appendChild(card);
        });

        const recommendations = $("businessRecommendations");

        recommendations.replaceChildren();

        if (!data.recommendations.length) {

            recommendations.appendChild(
                element(
                    "p",
                    "No major gaps detected against the supplied benchmarks."
                )
            );
        }

        data.recommendations.forEach(item => {

            recommendations.appendChild(element("p", item));
        });
    }

    function renderLeakage(data) {

        $("businessSummary").replaceChildren(

            metric("Marketing Shortfall", format(data.marketing_shortfall)),

            metric("Detected Issues", data.total_findings),

            metric("Critical Issues", data.critical_findings),

            metric("High Priority", data.high_findings)

        );

        const details = $("businessDetails");

        const recommendations = $("businessRecommendations");

        details.replaceChildren();

        recommendations.replaceChildren();

        if (!data.findings.length) {

            details.appendChild(
                element(
                    "p",
                    "No warning conditions detected in the supplied metrics."
                )
            );

            recommendations.appendChild(
                element(
                    "p",
                    "Continue monitoring campaign-level performance."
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

                element("p", item.description)

            );

            details.appendChild(card);

            recommendations.appendChild(
                element("p", item.action)
            );
        });
    }

    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        if (!csrf) {

            message("Refresh the page to restore the security token.", true);

            return;
        }

        if (!["business-health", "revenue-leakage"].includes(tool)) {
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

            message("Enter marketing performance data.", true);

            return;
        }

        setBusy(true);

        $("businessResults").hidden = true;

        message("Analyzing business performance...");

        try {

            const response = await fetch(
                "/api/business-intelligence/" + tool,
                {
                    method: "POST",
                    credentials: "same-origin",
                    cache: "no-store",
                    headers: {
                        "Content-Type": "application/json",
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
                throw new Error("Unexpected server response.");
            }

            const data = await response.json();

            if (!response.ok || !data.success) {

                throw new Error(
                    data.message || "Analysis failed."
                );
            }

            if (tool === "business-health") {
                renderHealth(data);
            } else {
                renderLeakage(data);
            }

            $("businessLimitations").replaceChildren();

            (data.limitations || []).forEach(note => {

                $("businessLimitations").appendChild(
                    element("li", note)
                );
            });

            $("businessResults").hidden = false;

            message("Business analysis completed successfully.");

        } catch (error) {

            message(error.message, true);

        } finally {

            setBusy(false);
        }
    });

})();