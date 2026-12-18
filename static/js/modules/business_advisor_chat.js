
(() => {

    const $ = id => document.getElementById(id);

    let state = null;
    let active = null;

    function message(role, text, label = "") {
        const thread = $("mnBusinessChat");

        const item = document.createElement("article");

        item.className =
            "mn-business-message mn-business-" + role;

        const heading = document.createElement("strong");

        heading.textContent = role === "user"
            ? "You"
            : role === "assistant"
                ? "MarketNova AI"
                : "Notice";

        const content = document.createElement("div");

        content.className = "mn-business-content";
        content.textContent = text;

        item.append(heading, content);

        if (label) {
            const small = document.createElement("small");

            small.className = "muted";
            small.textContent = label;

            item.appendChild(small);
        }

        thread.appendChild(item);

        thread.scrollTop = thread.scrollHeight;
    }

    function reset() {
        if (active) active.abort();

        state = null;
        active = null;

        $("mnBusinessChat").replaceChildren();
        $("mnBusinessQuestion").value = "";
        $("mnBusinessStatus").textContent = "";
        $("mnBusinessSend").disabled = false;
        $("mnBusinessSend").textContent = "Ask Advisor";

        message(
            "notice",
            "Welcome! Tell me your available budget and the type of business you are interested in."
        );
    }

    async function send() {
        if (active) return;

        const question = $("mnBusinessQuestion").value.trim();

        if (question.length < 3 || question.length > 700) {
            $("mnBusinessStatus").textContent =
                "Enter a valid business question.";
            return;
        }

        const csrf = document.querySelector(
            'meta[name="csrf-token"]'
        )?.content;

        if (!csrf) {
            $("mnBusinessStatus").textContent =
                "Refresh the page and try again.";
            return;
        }

        const live = $("mnBusinessLive").checked;
        const controller = new AbortController();

        active = controller;

        const timer = setTimeout(
            () => controller.abort(), 38000
        );

        message("user", question);

        $("mnBusinessQuestion").value = "";
        $("mnBusinessSend").disabled = true;
        $("mnBusinessSend").textContent = "Analyzing...";

        $("mnBusinessStatus").textContent = live
            ? "Requesting current market research..."
            : "Preparing business guidance...";

        try {
            const response = await fetch(
                "/api/intelligence/business-advisor",
                {
                    method: "POST",
                    credentials: "same-origin",
                    cache: "no-store",
                    signal: controller.signal,
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrf
                    },
                    body: JSON.stringify({
                        question,
                        chat_state: state,
                        live_research: live
                    })
                }
            );

            if (!response.headers.get("content-type")
                ?.includes("application/json")) {
                throw new Error(
                    "Unable to connect. Refresh and try again."
                );
            }

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(
                    data.message || "Advisor unavailable."
                );
            }

            if (active !== controller) return;

            state = data.chat_state;

            message(
                "assistant",
                data.answer,
                "Model: " + data.model + " | " + data.mode
            );

            $("mnBusinessStatus").textContent =
                live
                    ? "Research response received. Verify its sources."
                    : "General AI guidance; current market data not verified.";

        } catch (error) {
            if (active !== controller) return;

            message(
                "notice",
                error.name === "AbortError"
                    ? "Request timed out. Please try again."
                    : error.message
            );

            $("mnBusinessStatus").textContent =
                "The existing conversation is still available.";

        } finally {
            clearTimeout(timer);

            if (active === controller) {
                active = null;
                $("mnBusinessSend").disabled = false;
                $("mnBusinessSend").textContent = "Ask Advisor";
            }
        }
    }

    function calculate() {
        const ids = [
            "mnCalcBudget",
            "mnCalcSetup",
            "mnCalcUnits",
            "mnCalcPrice",
            "mnCalcCost",
            "mnCalcFixed"
        ];

        const result = $("mnCalcResult");

        result.replaceChildren();

        const values = ids.map(id => {
            const raw = $(id).value.trim();

            return raw === "" ? NaN : Number(raw);
        });

        if (values.some(value =>
            !Number.isFinite(value) || value < 0
            || value > 1000000000000
        )) {
            result.textContent =
                "Enter valid figures in all calculator fields.";
            return;
        }

        const [budget, setup, units, price, cost, fixed] = values;

        if (!Number.isInteger(units)) {
            result.textContent =
                "Monthly units must be a whole number.";
            return;
        }

        const revenue = units * price;
        const margin = price - cost;
        const operatingResult = units * margin - fixed;

        const format = value =>
            value.toLocaleString(undefined, {
                maximumFractionDigits: 2
            });

        const rows = [
            ["Remaining startup budget", format(budget - setup)],
            ["Estimated monthly revenue", format(revenue)],
            ["Estimated monthly operating result", format(operatingResult)],
            ["Contribution per unit", format(margin)],
            [
                "Break-even units per month",
                margin > 0
                    ? format(Math.ceil(fixed / margin))
                    : "No break-even at current unit margin"
            ]
        ];

        for (const [label, value] of rows) {
            const row = document.createElement("div");

            row.className = "mn-feasibility-result";

            const title = document.createElement("span");
            title.textContent = label;

            const number = document.createElement("strong");
            number.textContent = value;

            row.append(title, number);
            result.appendChild(row);
        }

        if (setup > budget) {
            const note = document.createElement("p");

            note.textContent =
                "Warning: initial setup exceeds your available budget.";

            result.appendChild(note);
        }
    }

    $("mnBusinessSend").addEventListener("click", send);

    $("mnBusinessNew").addEventListener("click", reset);

    $("mnCalculate").addEventListener("click", calculate);

    $("mnBusinessQuestion").addEventListener("keydown", event => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            send();
        }
    });

    document.querySelectorAll("[data-business-question]")
        .forEach(button => {
            button.addEventListener("click", () => {
                $("mnBusinessQuestion").value =
                    button.dataset.businessQuestion;

                $("mnBusinessQuestion").focus();
            });
        });

    reset();

})();
