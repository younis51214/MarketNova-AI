
(() => {

    "use strict";

    const $ = id => document.getElementById(id);

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    ).content;

    let report = null;
    let busy = false;

    const classes = {
        "Investigate now": "urgent",
        "Review evidence": "review",
        "Monitor": "monitor",
        "Insufficient evidence": "unknown"
    };

    function element(tag, text, className) {

        const e = document.createElement(tag);

        if (text !== undefined) e.textContent = text;
        if (className) e.className = className;

        return e;
    }

    function setBusy(value) {

        busy = value;

        ["scanButton", "simButton", "sample"].forEach(
            id => { $(id).disabled = value; }
        );
    }

    async function request(action, payload) {

        const response = await fetch(
            "/api/market-threat-radar/" + action,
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

        const data = await response.json().catch(() => ({}));

        if (!response.ok || !data.success) {

            throw new Error(
                data.message || "Threat intelligence request failed."
            );
        }

        return data;
    }

    function sourceLink(source) {

        const link = element("a", source.title);

        const url = new URL(source.url);

        if (
            !["http:", "https:"].includes(url.protocol)
            || url.username
            || url.password
        ) {

            return element("span", "Source link unavailable.");
        }

        link.href = url.href;
        link.target = "_blank";
        link.rel = "noopener noreferrer";

        return link;
    }

    function showRisk(risk) {

        $("riskTitle").textContent = risk.title;
        $("riskPriority").textContent = risk.priority;

        $("meaning").textContent = risk.meaning;
        $("riskBasis").textContent = risk.basis;
        $("prevention").textContent = risk.action;

        $("signalList").replaceChildren();
        $("impactChain").replaceChildren();
        $("warnings").replaceChildren();

        document.querySelectorAll(".risk-tile").forEach(button => {

            button.setAttribute(
                "aria-pressed",
                String(button.dataset.category === risk.category)
            );
        });

        if (!risk.signals.length) {

            $("signalList").append(
                element(
                    "p",
                    "No qualifying public research signal is attached."
                )
            );

        } else {

            risk.signals.forEach(signal => {

                const article = element(
                    "article",
                    undefined,
                    "source-record"
                );

                article.append(
                    element("p", signal.observation),
                    sourceLink(signal.source)
                );

                if (signal.source.date) {

                    article.append(element(
                        "p",
                        "Reported publication date: " + signal.source.date
                    ));
                }

                $("signalList").append(article);
            });
        }

        risk.chain.forEach((step, index) => {

            if (index) {

                $("impactChain").append(
                    element("div", "\u2193", "chain-arrow")
                );
            }

            $("impactChain").append(
                element("div", step, "chain-node")
            );
        });

        risk.warning.forEach(warning => {

            $("warnings").append(
                element("li", warning)
            );
        });
    }

    function render(data) {

        report = data.report;

        $("results").hidden = false;

        $("resultTitle").textContent =
            report.business + " - " + report.country;

        $("researchMode").textContent =
            report.live_research
                ? "Public research-linked assessment | " + report.model
                : "Local conditional exposure assessment";

        $("sourceCount").textContent =
            report.source_count + " linked research sources";

        $("notice").hidden = !report.notice;
        $("notice").textContent = report.notice || "";

        $("urgentCount").textContent = report.counts["Investigate now"];
        $("reviewCount").textContent = report.counts["Review evidence"];
        $("monitorCount").textContent = report.counts["Monitor"];
        $("unknownCount").textContent = report.counts["Insufficient evidence"];

        $("limitations").textContent = report.limitations;

        $("privateNotesSection").hidden = !report.notes;
        $("privateNotes").textContent = report.notes;

        $("heatmap").replaceChildren();
        $("actionPlan").replaceChildren();
        $("sources").replaceChildren();

        const sources = new Map();

        report.risks.forEach(risk => {

            const button = element(
                "button",
                undefined,
                "risk-tile " + classes[risk.priority]
            );

            button.type = "button";
            button.dataset.category = risk.category;
            button.setAttribute("aria-pressed", "false");

            button.append(
                element("strong", risk.title),
                element("span", risk.priority)
            );

            button.addEventListener("click", () => {
                showRisk(risk);
            });

            $("heatmap").append(button);

            const action = element("article");

            action.append(
                element("span", risk.priority, "priority"),
                element("h3", risk.title),
                element("p", risk.action)
            );

            $("actionPlan").append(action);

            risk.signals.forEach(signal => {
                sources.set(signal.source.url, signal.source);
            });
        });

        if (!sources.size) {

            $("sources").append(element(
                "p",
                "No public research sources are attached to this assessment."
            ));

        } else {

            sources.forEach(source => {

                const item = element(
                    "article",
                    undefined,
                    "source-record"
                );

                item.append(sourceLink(source));

                if (source.date) {

                    item.append(element(
                        "p",
                        "Reported publication date: " + source.date
                    ));
                }

                $("sources").append(item);
            });
        }

        showRisk(report.risks[0]);

        $("results").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    $("sample").addEventListener("click", () => {

        $("business").value = "Online clothing stores";
        $("country").value = "Pakistan";
        $("market").value = "Lahore";
        $("businessModel").value = "online";
        $("channel").value = "social";

        $("notes").value =
            "Fictional example: the business wants to investigate "
            + "customer acquisition and competitive pricing exposure.";

        document.querySelectorAll('[name="observed"]').forEach(input => {

            input.checked = [
                "competition",
                "advertising",
                "platform"
            ].includes(input.value);
        });

        $("live").checked = false;

        $("revenue").value = "500000";
        $("advertising").value = "60000";
        $("fixed").value = "80000";
        $("variable").value = "45";

        $("status").textContent =
            "Fictional example loaded. Edit any field before scanning.";
    });

    $("scanForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        setBusy(true);

        $("status").textContent = $("live").checked
            ? "Researching public market signals and assessing exposure..."
            : "Evaluating your reported business warning signals...";

        try {

            const data = await request("scan", {

                business: $("business").value,
                country: $("country").value,
                market: $("market").value,
                business_model: $("businessModel").value,
                channel: $("channel").value,
                notes: $("notes").value,

                observed: Array.from(
                    document.querySelectorAll(
                        '[name="observed"]:checked'
                    )
                ).map(input => input.value),

                live: $("live").checked
            });

            render(data);

            $("status").textContent = "Threat assessment completed.";

        } catch (error) {

            $("status").textContent = error.message;

        } finally {

            setBusy(false);
        }
    });

    $("salesDrop").addEventListener("input", () => {

        $("salesDropValue").textContent =
            $("salesDrop").value + "%";
    });

    $("adIncrease").addEventListener("input", () => {

        $("adIncreaseValue").textContent =
            $("adIncrease").value + "%";
    });

    $("simForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        setBusy(true);

        $("simStatus").textContent = "Calculating conditional impact...";

        try {

            const data = await request("simulate", {

                currency: $("currency").value,

                revenue: $("revenue").value.trim(),
                advertising: $("advertising").value.trim(),
                fixed: $("fixed").value.trim(),

                variable_percent: Number($("variable").value),
                sales_drop: Number($("salesDrop").value),
                ad_increase: Number($("adIncrease").value)
            });

            const result = data.simulation;

            const money = value => result.currency + " " + value;

            $("simulation").hidden = false;

            $("baseRevenue").textContent =
                money(result.baseline_revenue);

            $("newRevenue").textContent =
                money(result.revised_revenue);

            $("lostRevenue").textContent =
                money(result.revenue_reduction);

            $("baseContribution").textContent =
                money(result.baseline_contribution);

            $("newContribution").textContent =
                money(result.revised_contribution);

            $("contributionChange").textContent =
                money(result.contribution_change);

            $("newContribution").classList.toggle(
                "negative",
                result.revised_negative
            );

            $("revenueMeter").value = result.remaining_percent;

            $("simWarning").hidden = !result.revised_negative;

            $("simWarning").textContent =
                "Under these assumptions, revenue does not cover "
                + "the listed costs in the scenario.";

            $("simLimitations").textContent = result.limitations;

            $("simStatus").textContent = "Scenario calculated.";

            $("simulation").scrollIntoView({
                behavior: "smooth",
                block: "nearest"
            });

        } catch (error) {

            $("simStatus").textContent = error.message;

        } finally {

            setBusy(false);
        }
    });

})();
