"use strict";

(() => {

    const $ = id => document.getElementById(id);

    const form = $("planningForm");

    const tool = document.body.dataset.tool;

    const isBudget = tool === "budget-optimizer";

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

    function field(label, key, type, value = "") {

        const wrapper = element("label", label);

        const input = element("input");

        input.type = type;
        input.dataset.field = key;
        input.required = true;
        input.value = value;

        if (type === "number") {

            input.min = key === "spend" ? "0.01" : "0";
            input.max = "1000000000000";
            input.step = "0.01";

        } else {

            input.maxLength = 80;
        }

        wrapper.appendChild(input);

        return wrapper;
    }

    function addChannel(name = "", spend = "", revenue = "") {

        if (!isBudget || busy) return;

        const container = $("channelRows");

        if (container.children.length >= 20) {

            message("Maximum 20 channels allowed.", true);

            return;
        }

        const row = element(
            "div", null, "business-item"
        );

        const grid = element(
            "div", null, "input-grid"
        );

        grid.append(

            field("Channel Name", "name", "text", name),

            field("Historical Spend", "spend", "number", spend),

            field("Historical Revenue", "revenue", "number", revenue)

        );

        const remove = element(
            "button", "Remove Channel", "secondary"
        );

        remove.type = "button";

        remove.addEventListener("click", () => {

            if (busy) return;

            if (container.children.length <= 2) {

                message("At least two channels are required.", true);

                return;
            }

            row.remove();
        });

        row.append(grid, remove);

        container.appendChild(row);
    }

    if (isBudget) {

        addChannel();
        addChannel();

        $("addChannel").addEventListener(
            "click",
            () => addChannel()
        );
    }

    $("sampleButton").addEventListener("click", () => {

        if (isBudget) {

            form.elements.budget.value = 10000;

            $("channelRows").replaceChildren();

            addChannel("Google Ads", 4000, 20000);
            addChannel("Meta Ads", 3000, 12000);
            addChannel("Email Marketing", 1000, 4000);

        } else {

            const sample = {
                budget: 5000,
                cpc: 1,
                conversion_rate: 5,
                average_order_value: 100,
                product_cost_percentage: 30,
                fixed_costs: 2000
            };

            Object.entries(sample).forEach(([key, value]) => {

                form.elements.namedItem(key).value = value;
            });
        }

        $("planningResults").hidden = true;

        message("Synthetic sample data loaded.");
    });

    form.addEventListener("reset", () => {

        $("planningResults").hidden = true;

        $("message").hidden = true;

        if (isBudget) {

            $("channelRows").replaceChildren();

            addChannel();
            addChannel();
        }

        if (window.Plotly) {
            Plotly.purge($("planningChart"));
        }
    });

    function setBusy(value) {

        busy = value;

        form.querySelectorAll("input, button")
            .forEach(node => node.disabled = value);

        $("sampleButton").disabled = value;

        $("calculateButton").textContent = value
            ? "Calculating..."
            : "Calculate Results";
    }

    function metric(label, value) {

        const card = element(
            "article", null, "metric-card"
        );

        card.append(

            element("span", label),

            element("strong", value)

        );

        return card;
    }

    function detail(title, lines) {

        const card = element(
            "article", null, "business-item"
        );

        card.appendChild(element("h3", title));

        lines.forEach(line => {

            card.appendChild(element("p", line));
        });

        $("details").appendChild(card);
    }

    async function chart(data) {

        const target = $("planningChart");

        if (!window.Plotly) {

            target.textContent =
                "Chart library unavailable. Numerical results remain available.";

            return;
        }

        const layout = {
            paper_bgcolor: "transparent",
            plot_bgcolor: "transparent",
            font: {color: "#cbd5e1"},
            autosize: true,
            height: 380,
            margin: {t: 30, b: 60, l: 65, r: 20}
        };

        const config = {
            responsive: true,
            displaylogo: false
        };

        try {

            await Plotly.react(
                target,
                data,
                layout,
                config
            );

        } catch {

            Plotly.purge(target);

            target.textContent =
                "Chart could not be displayed. Review detailed results below.";
        }
    }

    async function renderBudget(data) {

        $("summary").replaceChildren(

            metric("Total Budget", format(data.budget)),

            metric("Estimated Revenue", format(data.estimated_revenue)),

            metric("Estimated ROAS", format(data.estimated_roas) + "x"),

            metric("Difference vs Baseline", format(data.estimated_difference))

        );

        data.allocations.forEach(item => {

            detail(item.channel, [

                "Historical ROAS: " + format(item.historical_roas) + "x",

                "Recommended Budget: " + format(item.recommended_budget),

                "Allocation: " + format(item.allocation_percentage) + "%",

                "Estimated Revenue: " + format(item.estimated_revenue)

            ]);
        });

        await chart([{

            type: "pie",

            hole: 0.45,

            labels: data.allocations.map(item => item.channel),

            values: data.allocations.map(
                item => item.recommended_budget
            ),

            textinfo: "percent",

            hoverinfo: "label+value+percent"

        }]);
    }

    async function renderSimulator(data) {

        $("summary").replaceChildren(

            metric("Estimated Revenue", format(data.estimated_revenue)),

            metric("Estimated Profit", format(data.estimated_profit)),

            metric("Estimated Orders", format(data.estimated_orders)),

            metric("Estimated ROAS", format(data.roas) + "x"),

            metric("Total Costs", format(data.total_costs)),

            metric("Break-even Orders", format(data.break_even_orders))

        );

        data.scenarios.forEach(item => {

            detail(item.scenario, [

                "Conversion Rate: " + format(item.conversion_rate) + "%",

                "Estimated Revenue: " + format(item.revenue),

                "Estimated Profit: " + format(item.estimated_profit)

            ]);
        });

        await chart([

            {
                type: "bar",
                name: "Revenue",
                x: data.scenarios.map(item => item.scenario),
                y: data.scenarios.map(item => item.revenue)
            },

            {
                type: "bar",
                name: "Estimated Profit",
                x: data.scenarios.map(item => item.scenario),
                y: data.scenarios.map(item => item.estimated_profit)
            }

        ]);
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

            payload[key] = Number(value);
        }

        if (isBudget) {

            payload.channels = Array.from(
                $("channelRows").children
            ).map(row => ({

                name: row.querySelector(
                    '[data-field="name"]'
                ).value.trim(),

                spend: Number(row.querySelector(
                    '[data-field="spend"]'
                ).value),

                revenue: Number(row.querySelector(
                    '[data-field="revenue"]'
                ).value)

            }));
        }

        setBusy(true);

        $("planningResults").hidden = true;

        message("Calculating business results...");

        try {

            const response = await fetch(

                "/api/planning/" + tool,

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
                    data.message || "Calculation failed."
                );
            }

            $("details").replaceChildren();

            $("limitations").replaceChildren();

            data.limitations.forEach(note => {

                $("limitations").appendChild(
                    element("li", note)
                );
            });

            $("planningResults").hidden = false;

            if (isBudget) {

                await renderBudget(data);

            } else {

                await renderSimulator(data);
            }

            message("Calculation completed successfully.");

        } catch (error) {

            $("planningResults").hidden = true;

            message(error.message, true);

        } finally {

            setBusy(false);
        }
    });

})();