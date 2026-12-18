
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    let report = null;
    let allocations = [];
    let selectedStrategy = 1;
    let busy = false;

    function el(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) node.textContent = text;
        if (className) node.className = className;

        return node;
    }

    function profile() {

        return {
            business: $("business").value.trim(),
            country: $("country").value.trim(),
            audience: $("audience").value.trim(),
            audience_type: $("audienceType").value,
            budget: $("budget").value,
            currency: $("currency").value,
            goal: $("goal").value,
            duration: Number($("duration").value),
            reserve: Number($("reserve").value),
            channels: [...document.querySelectorAll(
                'input[name="channel"]:checked'
            )].map(input => input.value)
        };
    }

    function money(cents) {

        return report.currency + " " +
            (cents / 100).toLocaleString(
                undefined,
                {maximumFractionDigits: 2}
            );
    }

    function readMoney(value) {

        if (!/^\d+(?:\.\d{1,2})?$/.test(value)) return null;

        const number = Math.round(Number(value) * 100);

        return Number.isSafeInteger(number) && number <= 100000000000
            ? number
            : null;
    }

    function number(id) {

        const value = $(id).value;

        if (value === "") return null;

        const result = Number(value);

        return Number.isFinite(result) && result >= 0
            ? result : null;
    }

    function card(title, value) {

        const node = el("article", undefined, "metric");

        node.append(el("small", title), el("strong", value));

        return node;
    }

    async function generate(action) {

        if (busy || !$("budgetForm").reportValidity()) return;

        if (action === "personalize" && !$("consent").checked) {

            $("status").textContent =
                "Confirm AI data-sharing permission first.";

            return;
        }

        busy = true;
        $("generate").disabled = true;
        $("personalize").disabled = true;

        $("status").textContent = "Preparing campaign strategies...";

        try {

            const response = await fetch(
                "/api/budget-command/" + action,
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
                        profile: profile(),
                        consent: $("consent").checked
                    })
                }
            );

            const data = await response.json().catch(() => ({}));

            if (!response.ok || !data.success) {

                throw new Error(
                    data.message || "Campaign planning unavailable."
                );
            }

            render(data.report);

            $("status").textContent =
                data.report.notice || "Campaign strategies ready.";

        } catch (error) {

            $("status").textContent = error.message;

        } finally {

            busy = false;
            $("generate").disabled = false;
            $("personalize").disabled = false;
        }
    }

    function render(data) {

        report = data;

        $("results").hidden = false;

        $("summaryCards").replaceChildren(
            card("Total available budget", money(report.budget)),
            card("Protected reserve", money(report.reserve)),
            card("Campaign spending", money(report.spendable))
        );

        $("planSummary").textContent = report.summary;
        $("model").textContent = "Planning engine: " + report.model;
        $("notice").textContent = report.notice;
        $("limitations").textContent = report.limitations;

        $("strategyButtons").replaceChildren();

        report.strategies.forEach((strategy, index) => {

            const button = el("button", strategy.name, "secondary");

            button.type = "button";

            button.addEventListener("click", () => {
                choose(index);
            });

            $("strategyButtons").append(button);
        });

        $("performance").replaceChildren();

        report.strategies[1].allocations.forEach(channel => {

            const row = el("div", undefined, "performance-row");

            row.dataset.channel = channel.id;

            const spend = el("input");
            spend.type = "number";
            spend.min = "0";
            spend.step = ".01";
            spend.placeholder = "Measured spend";
            spend.className = "measured-spend";
            spend.setAttribute("aria-label", channel.name + " measured spend");

            const conversions = el("input");
            conversions.type = "number";
            conversions.min = "0";
            conversions.step = "1";
            conversions.placeholder = "Observed conversions";
            conversions.className = "measured-conversions";
            conversions.setAttribute("aria-label", channel.name + " conversions");

            row.append(
                el("strong", channel.name),
                spend,
                conversions
            );

            $("performance").append(row);
        });

        $("roadmap").replaceChildren();

        report.roadmap.forEach(phase => {

            const article = el("article", undefined, "battle-card");

            article.append(
                el("small", phase.days),
                el("h3", phase.title),
                el("p", phase.detail)
            );

            $("roadmap").append(article);
        });

        $("moveStatus").textContent = "";
        $("performanceStatus").textContent = "";

        choose(1);

        $("results").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    function choose(index) {

        selectedStrategy = index;

        const strategy = report.strategies[index];

        allocations = strategy.allocations.map(item => ({...item}));

        [...$("strategyButtons").children].forEach((button, i) => {
            button.classList.toggle("active", i === index);
            button.setAttribute("aria-pressed", String(i === index));
        });

        $("strategyTitle").textContent = strategy.name + " strategy";
        $("strategyDescription").textContent = strategy.description;

        for (const id of ["fromChannel", "toChannel"]) {

            $(id).replaceChildren();

            allocations.forEach(channel => {

                const option = el("option", channel.name);

                option.value = channel.id;

                $(id).append(option);
            });
        }

        $("toChannel").selectedIndex = 1;

        $("moveStatus").textContent = "";
        $("performanceStatus").textContent = "";

        draw();
    }

    function draw() {

        $("allocation").replaceChildren();
        $("battleCards").replaceChildren();

        allocations.forEach(channel => {

            const box = el("article", undefined, "allocation-row");

            const heading = el("div", undefined, "heading");

            const percent = report.spendable
                ? channel.amount / report.spendable * 100
                : 0;

            heading.append(
                el("strong", channel.name),
                el("strong", money(channel.amount) + " ? " + percent.toFixed(1) + "%")
            );

            const bar = el("progress");

            bar.max = Math.max(report.spendable, 1);
            bar.value = channel.amount;

            box.append(heading, bar, el("p", channel.reason));

            $("allocation").append(box);

            const battle = el("article", undefined, "battle-card");

            battle.append(
                el("h3", channel.name),
                el("strong", money(channel.amount)),
                el("p", "Recommended format: " + channel.format),
                el("p", "Measurement: " + channel.metric),
                el("p", "Channel rationale: " + channel.reason)
            );

            $("battleCards").append(battle);
        });

        const messages = [];

        if (report.reserve / report.budget < 0.1) {

            messages.push("Review: Protected reserve is below 10%.");
        }

        if (
            allocations.some(channel =>
                channel.amount > report.spendable * 0.6
            )
        ) {

            messages.push("Review: More than 60% of campaign spend is concentrated in one channel.");
        }

        if (!messages.length) {

            messages.push("No allocation concentration or reserve flag under the illustrative screening rules.");
        }

        messages.push(
            "Allocation weights alone do not establish campaign performance."
        );

        $("guardrails").replaceChildren(
            el("h3", "Budget Protection"),
            ...messages.map(message => el("p", message))
        );

        stress();
    }

    $("moveButton").addEventListener("click", () => {

        const from = allocations.find(
            item => item.id === $("fromChannel").value
        );

        const to = allocations.find(
            item => item.id === $("toChannel").value
        );

        const amount = readMoney($("moveAmount").value);

        if (
            !from || !to || from === to ||
            amount === null || amount <= 0 ||
            amount > from.amount
        ) {

            $("moveStatus").textContent =
                "Select two different channels and an available amount.";

            return;
        }

        from.amount -= amount;
        to.amount += amount;

        draw();

        $("moveStatus").textContent =
            "Budget moved. Total allocation and reserve preserved.";

        $("moveAmount").value = "";
    });

    function stress() {

        if (!report) return;

        const cut = Number($("cut").value);
        const increase = Number($("cost").value);
        const drop = Number($("drop").value);

        $("cutValue").textContent = cut + "%";
        $("costValue").textContent = increase + "%";
        $("dropValue").textContent = drop + "%";

        const reduced = Math.floor(
            report.spendable * (100 - cut) / 100
        );

        const cpc = number("cpc");
        const cvr = number("cvr");
        const margin = number("margin");

        const cards = [
            card("Baseline campaign spend", money(report.spendable)),
            card("Stressed campaign spend", money(reduced))
        ];

        if (cpc !== null && cpc > 0 && cvr !== null && cvr <= 100) {

            const baseClicks = Math.floor(report.spendable / 100 / cpc);

            const newClicks = Math.floor(
                reduced / 100 / (cpc * (1 + increase / 100))
            );

            if (
                Number.isSafeInteger(baseClicks)
                && Number.isSafeInteger(newClicks)
            ) {

                cards.push(
                    card("Baseline scenario conversions",
                         Math.floor(baseClicks * cvr / 100).toLocaleString()),
                    card("Stressed scenario conversions",
                         Math.floor(newClicks * cvr / 100 * (1 - drop / 100)).toLocaleString())
                );
            }
        }

        if (margin !== null && margin > 0) {

            const baseline = Math.ceil(report.spendable / 100 / margin);
            const stressed = Math.ceil(reduced / 100 / margin);

            if (
                Number.isSafeInteger(baseline)
                && Number.isSafeInteger(stressed)
            ) {

                cards.push(
                    card("Baseline break-even conversions", baseline.toLocaleString()),
                    card("Stressed break-even conversions", stressed.toLocaleString())
                );
            }
        }

        $("stressResult").replaceChildren(...cards);
    }

    $("optimize").addEventListener("click", () => {

        if (!report) return;

        const target = readMoney($("targetCPA").value);

        if (!target) {

            $("performanceStatus").textContent =
                "Enter your actual target cost per conversion.";

            return;
        }

        const evidence = [];

        for (const row of $("performance").children) {

            const spendInput = row.querySelector(".measured-spend");
            const conversionInput = row.querySelector(".measured-conversions");

            if (!spendInput.value && !conversionInput.value) continue;

            const spend = readMoney(spendInput.value);
            const conversions = Number(conversionInput.value);

            if (
                spend === null || spend <= 0
                || conversionInput.value === ""
                || !Number.isSafeInteger(conversions)
                || conversions < 0
            ) {

                $("performanceStatus").textContent =
                    "Enter valid paired spend and conversion records.";

                return;
            }

            if (conversions < 5) continue;

            evidence.push({
                id: row.dataset.channel,
                cpa: spend / conversions
            });
        }

        const stronger = evidence
            .filter(item => item.cpa <= target)
            .sort((a, b) => a.cpa - b.cpa);

        const weaker = evidence
            .filter(item => item.cpa > target)
            .sort((a, b) => b.cpa - a.cpa);

        if (!stronger.length || !weaker.length) {

            $("performanceStatus").textContent =
                "Insufficient comparable evidence for reallocation. "
                + "At least one measured channel must meet the target "
                + "and one must exceed it.";

            return;
        }

        const source = allocations.find(
            item => item.id === weaker[0].id
        );

        const destination = allocations.find(
            item => item.id === stronger[0].id
        );

        const capacity = Math.max(
            0, Math.floor(report.spendable * 0.6) - destination.amount
        );

        const transfer = Math.min(
            Math.floor(source.amount * 0.2),
            capacity
        );

        if (transfer <= 0) {

            $("performanceStatus").textContent =
                "No transfer recommended within the protection constraints.";

            return;
        }

        source.amount -= transfer;
        destination.amount += transfer;

        draw();

        $("performanceStatus").textContent =
            "Planning scenario: moved " + money(transfer)
            + " from " + source.name
            + " to " + destination.name
            + ". Review the measured evidence before implementation.";
    });

    for (const id of ["cut", "cost", "drop", "cpc", "cvr", "margin"]) {

        $(id).addEventListener("input", stress);
    }

    $("budgetForm").addEventListener("submit", event => {

        event.preventDefault();

        generate("plan");
    });

    $("personalize").addEventListener("click", () => {

        generate("personalize");
    });

});
