
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    let token = null;
    let report = null;
    let previousTimeline = null;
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
            market: $("market").value.trim(),
            objective: $("objective").value.trim(),
            currency: $("currency").value,
            initial_cash: $("initialCash").value,
            units: Number($("units").value),
            capacity: Number($("capacity").value),
            price: $("price").value,
            unit_cost: $("unitCost").value,
            fixed_cost: $("fixedCost").value,
            duration: Number($("duration").value)
        };
    }

    function money(cents) {

        return report.profile.currency + " "
            + (cents / 100).toLocaleString(
                undefined,
                {maximumFractionDigits: 2}
            );
    }

    function card(title, value) {

        const node = el("article", undefined, "metric");

        node.append(
            el("small", title),
            el("strong", String(value))
        );

        return node;
    }

    async function request(action, payload) {

        const response = await fetch(
            "/api/business-arena/" + action,
            {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": document.querySelector(
                        'meta[name="csrf-token"]'
                    ).content
                },
                body: JSON.stringify(payload)
            }
        );

        const data = await response.json().catch(() => ({}));

        if (!response.ok || !data.success) {

            throw new Error(
                data.message || "Simulation unavailable."
            );
        }

        return data;
    }

    function setBusy(value) {

        busy = value;

        for (const id of ["startButton", "boardButton", "restart"]) {

            $(id).disabled = value;
        }

        document.querySelectorAll(
            ".decision-button, .replay-button"
        ).forEach(button => {

            button.disabled = value;
        });
    }

    async function run(action, payload, status) {

        if (busy) return;

        setBusy(true);

        $(status).textContent = "Calculating simulation...";

        try {

            const data = await request(action, payload);

            if (action === "start") {

                previousTimeline = null;

                $("setup").hidden = true;

                $("example").disabled = false;

            } else if (action === "rewind") {

                previousTimeline = {
                    timeline: report.timeline.map(item => ({...item})),
                    initialCash: report.profile.initial_cash
                };
            }

            token = data.token;

            render(data.report);

            $(status).textContent =
                action === "rewind"
                ? "Alternative timeline ready."
                : "Simulation updated.";

        } catch (error) {

            $(status).textContent = error.message;

        } finally {

            setBusy(false);
        }
    }

    function renderComparison() {

        $("comparisonPanel").hidden = previousTimeline === null;

        if (!previousTimeline) return;

        const round = report.month;

        const previous = previousTimeline.timeline.find(
            item => item.month === round
        );

        if (!previous && round !== 0) {

            $("comparison").replaceChildren();

            $("comparisonNote").textContent =
                "Continue the alternate branch to compare matching months.";

            return;
        }

        const oldCash = round === 0
            ? previousTimeline.initialCash
            : previous.cash;

        $("comparison").replaceChildren(
            card("Original cash balance", money(oldCash)),
            card("Alternative cash balance", money(report.cash)),
            card("Modeled difference", money(report.cash - oldCash))
        );

        $("comparisonNote").textContent =
            "Comparison at the same simulated month: " + round
            + ". No actual business outcome is implied.";
    }

    function render(data) {

        report = data;

        $("arena").hidden = false;

        $("businessTitle").textContent = report.profile.business;

        $("roundStatus").textContent =
            "Completed months: " + report.month
            + " / " + report.profile.duration;

        $("metrics").replaceChildren(
            card("Current cash", money(report.cash)),
            card("Cumulative collected revenue", money(report.revenue)),
            card("Cumulative operating costs", money(report.costs)),
            card("Modeled operating surplus", money(report.surplus))
        );

        const survival = $("survivalStatus");

        survival.replaceChildren();

        if (report.cash_shortfall > 0) {

            survival.append(
                el(
                    "p",
                    "Cash shortfall: " + money(report.cash_shortfall)
                    + ". Simulation stopped because no new financing is assumed.",
                    "danger-notice"
                )
            );

        } else if (report.complete) {

            survival.append(
                el(
                    "p",
                    "Simulation completed with a non-negative modeled cash balance.",
                    "success-notice"
                )
            );

        } else {

            survival.append(
                el("p", "Simulation active.", "success-notice")
            );
        }

        $("choices").replaceChildren();

        const event = report.next_event;

        if (!event) {

            $("eventTitle").textContent = "Simulation Finished";

            $("eventDescription").textContent =
                "Review the report or replay a previous month.";

        } else {

            $("eventTitle").textContent =
                "Month " + (report.month + 1)
                + " ? " + event.title;

            $("eventDescription").textContent =
                event.description;

            event.choices.forEach(choice => {

                const box = el("article", undefined, "decision");

                const title = el("h3", choice.title);

                const effects = el(
                    "p",
                    "Demand " + choice.demand + "% ? "
                    + "Price " + choice.price + "% ? "
                    + "Unit cost " + choice.cost + "% ? "
                    + "Fixed cost " + choice.fixed + "% ? "
                    + "Capacity " + choice.capacity + "% ? "
                    + "Refunds " + choice.refunds + "% of gross sales ? "
                    + "Extra expense " + choice.extra + "% of baseline fixed costs"
                );

                const button = el(
                    "button",
                    "Make This Decision",
                    "decision-button"
                );

                button.type = "button";

                button.addEventListener("click", () => {

                    run("turn", {
                        token,
                        choice: choice.id
                    }, "turnStatus");
                });

                box.append(title, effects, button);

                $("choices").append(box);
            });
        }

        $("timeline").replaceChildren();

        const scale = Math.max(
            1,
            report.profile.initial_cash,
            ...report.timeline.map(item => Math.abs(item.cash))
        );

        report.timeline.forEach(item => {

            const row = el("article", undefined, "timeline-row");

            const heading = el("div", undefined, "heading");

            heading.append(
                el("h3", "Month " + item.month + " ? " + item.event),
                el("strong", money(item.cash),
                   item.cash < 0 ? "negative" : "positive")
            );

            const bar = el("progress");

            bar.max = scale;
            bar.value = Math.abs(item.cash);

            const rewind = el(
                "button",
                "Replay This Month",
                "secondary replay-button"
            );

            rewind.type = "button";

            rewind.addEventListener("click", () => {

                run("rewind", {
                    token,
                    keep: item.month - 1
                }, "turnStatus");
            });

            row.append(
                heading,
                el("p", "Decision: " + item.decision),
                bar,
                el(
                    "p",
                    "Units sold: " + item.units
                    + " | Revenue: " + money(item.revenue)
                    + " | Costs: " + money(item.costs)
                ),
                el(
                    "p",
                    "Operating surplus: " + money(item.surplus)
                    + " | Refunds: " + money(item.refunds)
                    + " | Unmet modeled demand: " + item.unmet_demand
                ),
                rewind
            );

            $("timeline").append(row);
        });

        if (!report.timeline.length) {

            $("timeline").append(
                el("p", "Choose your first CEO decision to begin.")
            );
        }

        $("reportSummary").replaceChildren(
            card(
                "Baseline break-even units / month",
                report.break_even_units === null
                    ? "Not achievable at baseline unit margin"
                    : report.break_even_units.toLocaleString()
            ),
            card("Cash funding shortfall", money(report.cash_shortfall)),
            card("Decisions completed", report.month)
        );

        $("limitations").textContent = report.limitations;

        $("boardroom").replaceChildren();

        $("boardStatus").textContent =
            "Consult the boardroom for the current scenario.";

        renderComparison();

        $("eventPanel").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    $("setupForm").addEventListener("submit", event => {

        event.preventDefault();

        run("start", {
            profile: profile(),
            confirmed: $("confirmed").checked
        }, "status");
    });

    $("example").addEventListener("click", () => {

        if (busy) return;

        $("business").value = "Online clothing store";
        $("market").value = "Pakistan";
        $("objective").value = "Evaluate cash sustainability";
        $("currency").value = "PKR";
        $("initialCash").value = "1000000";
        $("units").value = "400";
        $("capacity").value = "500";
        $("price").value = "3500";
        $("unitCost").value = "1900";
        $("fixedCost").value = "450000";
        $("duration").value = "6";
        $("confirmed").checked = false;

        $("status").textContent =
            "Illustrative assumptions loaded. Review and confirm them.";
    });

    $("restart").addEventListener("click", () => {

        if (busy) return;

        $("setup").hidden = false;

        $("setup").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

        $("status").textContent =
            "Enter revised assumptions to start a new simulation.";
    });

    $("boardButton").addEventListener("click", async () => {

        if (busy || !token) return;

        if (!$("consent").checked) {

            $("boardStatus").textContent =
                "Confirm AI data-sharing permission.";

            return;
        }

        setBusy(true);

        $("boardStatus").textContent =
            "Consulting virtual advisory perspectives...";

        try {

            const data = await request("boardroom", {
                token,
                consent: true
            });

            const result = data.boardroom;

            $("boardroom").replaceChildren();

            for (const [key, title] of [
                ["finance", "Virtual CFO"],
                ["marketing", "Virtual Marketing Director"],
                ["operations", "Virtual Operations Manager"]
            ]) {

                const box = el("article", undefined, "board-card");

                box.append(
                    el("h3", title),
                    el("p", result[key])
                );

                $("boardroom").append(box);
            }

            $("boardStatus").textContent =
                result.notice || "Model: " + result.model
                + " | Simulated interpretation";

        } catch (error) {

            $("boardStatus").textContent = error.message;

        } finally {

            setBusy(false);
        }
    });

});
