"use strict";

(() => {

    const $ = id => document.getElementById(id);

    const form = $("advisorForm");

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    )?.content;

    let busy = false;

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

    function setBusy(value) {

        busy = value;

        form.querySelectorAll("input, button")
            .forEach(node => node.disabled = value);

        $("sampleButton").disabled = value;

        $("generateButton").textContent = value

            ? "Analyzing Marketing Performance..."

            : "Generate Marketing Strategy";

    }

    $("sampleButton").addEventListener("click", () => {

        const sample = {

            revenue: 8000,

            marketing_spend: 5000,

            impressions: 100000,

            clicks: 1800,

            conversions: 45,

            customers: 30

        };

        Object.entries(sample).forEach(([key, value]) => {

            form.elements.namedItem(key).value = value;

        });

        $("advisorResults").hidden = true;

        message("Synthetic sample data loaded.");

    });

    form.addEventListener("reset", () => {

        $("advisorResults").hidden = true;

        $("message").hidden = true;

    });

    function metricCard(label, value) {

        const card = element("article", null, "metric-card");

        card.append(

            element("span", label),

            element("strong", value)

        );

        return card;

    }

    function renderResults(data) {

        const summary = data.summary || {};

        $("advisorSummary").replaceChildren(

            metricCard("Recommendations", summary.total ?? 0),

            metricCard("Critical Issues", summary.critical ?? 0),

            metricCard("High Priority", summary.high ?? 0),

            metricCard("Growth Opportunities", summary.opportunities ?? 0)

        );

        const container = $("advisorRecommendations");

        container.replaceChildren();

        const recommendations = data.recommendations || [];

        if (!recommendations.length) {

            container.appendChild(

                element(
                    "p",
                    "No recommendations available for the supplied metrics."
                )

            );

        }

        recommendations.forEach(item => {

            const allowed = [

                "critical",
                "high",
                "medium",
                "opportunity",
                "informational"

            ];

            const priority = allowed.includes(item.priority)

                ? item.priority

                : "informational";

            const card = element(
                "article",
                null,
                "advisor-card " + priority
            );

            card.append(

                element(
                    "span",
                    priority.toUpperCase(),
                    "advisor-priority"
                ),

                element(
                    "span",
                    item.category,
                    "advisor-category"
                ),

                element("h3", item.title),

                element("p", item.reason),

                element("strong", "Recommended Actions")

            );

            const list = element("ul");

            (item.actions || []).forEach(action => {

                list.appendChild(element("li", action));

            });

            card.appendChild(list);

            container.appendChild(card);

        });

        const limitations = $("advisorLimitations");

        limitations.replaceChildren();

        (data.limitations || []).forEach(note => {

            limitations.appendChild(element("li", note));

        });

        $("advisorResults").hidden = false;

        $("advisorResults").scrollIntoView({

            behavior: "smooth",

            block: "start"

        });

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

        $("advisorResults").hidden = true;

        setBusy(true);

        message("Generating marketing recommendations...");

        try {

            const response = await fetch(

                "/api/intelligence/advisor",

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

            renderResults(data);

            message("Marketing recommendations generated.");

        } catch (error) {

            message(error.message, true);

        } finally {

            setBusy(false);

        }

    });

})();