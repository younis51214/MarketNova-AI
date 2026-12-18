
(() => {
    const $ = id => document.getElementById(id);
    const fmt = n => Number(n).toLocaleString(
        undefined, {maximumFractionDigits: 2}
    );

    let context = null;
    let figures = {};
    let active = null;
    let chatState = null;

    function pick(raw, names) {
        for (const name of names) {
            const value = raw[name];
            if (typeof value === "number" &&
                Number.isFinite(value) && value >= 0) {
                return value;
            }
        }
        return null;
    }

    function add(parent, text, cls) {
        const node = document.createElement("div");
        node.className = cls;
        node.textContent = text;
        parent.appendChild(node);
    }

    function stage(parent, name, value) {
        const div = document.createElement("div");
        div.className = "mn-stage";

        const strong = document.createElement("strong");
        strong.textContent = value === null ? "N/A" : fmt(value);

        div.appendChild(strong);
        div.appendChild(document.createTextNode(name));
        parent.appendChild(div);
    }

    function simulation() {
        const parent = $("mnBudgetOutput");
        parent.replaceChildren();

        const multiplier = Number($("mnBudget").value) / 100;

        $("mnBudgetLabel").textContent =
            Math.round(multiplier * 100) + "%";

        if (figures.spend === null || figures.spend <= 0) {
            add(parent, "Enter positive marketing spend.", "muted");
            return;
        }

        const rows = [
            ["Scenario spending", figures.spend * multiplier],
            ["Estimated revenue", figures.revenue === null
                ? null : figures.revenue * multiplier],
            ["Estimated conversions", figures.conversions === null
                ? null : Math.round(figures.conversions * multiplier)],
            ["Estimated customers", figures.customers === null
                ? null : Math.round(figures.customers * multiplier)]
        ];

        for (const [name, value] of rows) {
            add(
                parent,
                name + ": " + (value === null ? "N/A" : fmt(value)),
                "mn-budget-item"
            );
        }
    }

    function appendMessage(role, text, model = "") {
        const thread = $("mnAIAnswer");

        const item = document.createElement("article");
        item.className = "mn-chat-message mn-chat-" + role;

        const heading = document.createElement("strong");
        heading.textContent = role === "user"
            ? "You"
            : role === "assistant"
                ? "MarketNova AI"
                : "Notice";

        const content = document.createElement("div");
        content.className = "mn-chat-content";
        content.textContent = text;

        item.append(heading, content);

        if (model) {
            const label = document.createElement("small");
            label.className = "muted";
            label.textContent = "Model: " + model;
            item.appendChild(label);
        }

        thread.appendChild(item);
        thread.scrollTop = thread.scrollHeight;
    }

    function showFacts(facts) {
        const grid = $("mnVerifiedGrid");
        grid.replaceChildren();

        for (const item of Object.values(facts || {})) {
            const row = document.createElement("div");
            row.className = "mn-budget-item";

            const label = document.createElement("span");
            label.textContent = item.label;

            const value = document.createElement("strong");
            value.textContent = item.value;

            row.append(label, value);
            grid.appendChild(row);
        }

        $("mnVerifiedFacts").hidden = !grid.children.length;
        $("mnVerifiedFacts").open = true;
    }

    function resetChat() {
        if (active) active.abort();

        active = null;
        chatState = null;

        $("mnAIAnswer").replaceChildren();
        $("mnVerifiedGrid").replaceChildren();
        $("mnVerifiedFacts").hidden = true;
        $("mnQuestion").value = "";
        $("mnAIModel").textContent = context
            ? "Ready for your marketing questions."
            : "";

        $("mnAskButton").textContent = "Ask AI";
        $("mnAskButton").disabled = !context;
        $("mnNewChat").disabled = !context;
    }

    function clear() {
        context = null;
        resetChat();
    }

    function render(data, raw) {
        clear();

        context = data.marketing_ai_context || null;

        figures = {
            revenue: pick(raw, ["revenue", "total_revenue"]),
            spend: pick(raw, [
                "spend", "marketing_spend", "ad_spend",
                "marketing_cost", "marketing_budget", "cost", "budget"
            ]),
            impressions: pick(raw, ["impressions"]),
            clicks: pick(raw, ["clicks"]),
            conversions: pick(raw, ["conversions"]),
            customers: pick(raw, ["customers", "acquired_customers"])
        };

        const f = figures;
        const summary = [];

        if (f.revenue !== null && f.spend > 0) {
            summary.push(
                "Revenue-to-spend ratio: "
                + fmt(f.revenue / f.spend) + "x."
            );
        }

        if (f.impressions > 0 && f.clicks !== null) {
            summary.push(
                "Click-through rate: "
                + fmt(100 * f.clicks / f.impressions) + "%."
            );
        }

        if (f.clicks > 0 && f.conversions !== null) {
            summary.push(
                "Conversion rate: "
                + fmt(100 * f.conversions / f.clicks) + "%."
            );
        }

        $("mnPerformanceSummary").textContent =
            summary.join(" ") ||
            "More input metrics are needed for these comparisons.";

        const funnel = $("mnFunnel");
        funnel.replaceChildren();

        stage(funnel, "Impressions", f.impressions);

        if (f.impressions > 0 && f.clicks !== null) {
            add(funnel, fmt(100 * f.clicks / f.impressions)
                + "% click-through rate", "mn-ratio");
        }

        stage(funnel, "Clicks", f.clicks);

        if (f.clicks > 0 && f.conversions !== null) {
            add(funnel, fmt(100 * f.conversions / f.clicks)
                + "% conversion rate", "mn-ratio");
        }

        stage(funnel, "Conversions", f.conversions);

        $("mnBudget").value = "100";
        simulation();

        $("mnAskButton").disabled = !context;
        $("mnNewChat").disabled = !context;

        if (context) {
            $("mnAIModel").textContent =
                "Ready for your marketing questions.";
        }

        if (!context) {
            $("mnAIAnswer").textContent =
                "AI context unavailable. Core analytics remain available.";
        }
    }

    async function ask() {
        if (!context || active) return;

        const question = $("mnQuestion").value.trim();

        if (question.length < 3 || question.length > 240) {
            $("mnAIModel").textContent =
                "Enter a valid marketing question.";
            return;
        }

        const csrf = document.querySelector(
            'meta[name="csrf-token"]'
        )?.content;

        if (!csrf) {
            $("mnAIModel").textContent =
                "Refresh the page and try again.";
            return;
        }

        const controller = new AbortController();
        active = controller;

        const timer = setTimeout(
            () => controller.abort(), 25000
        );

        appendMessage("user", question);

        $("mnQuestion").value = "";
        $("mnAskButton").disabled = true;
        $("mnAskButton").textContent = "Analyzing...";
        $("mnAIModel").textContent = "Analyzing your question...";

        try {
            const response = await fetch(
                "/api/marketing-analytics/ask",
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
                        context,
                        chat_state: chatState,
                        scenario_percent: Number($("mnBudget").value)
                    })
                }
            );

            if (!response.headers.get("content-type")
                ?.includes("application/json")) {
                throw new Error(
                    "Unable to connect. Refresh and try again."
                );
            }

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(
                    result.message || "AI request failed."
                );
            }

            if (active !== controller) return;

            chatState = result.chat_state;

            appendMessage(
                "assistant",
                result.answer,
                result.model
            );

            showFacts(result.facts);

            $("mnAIModel").textContent =
                "AI interpretation. Numerical figures are calculated by Python.";

        } catch (error) {
            if (active !== controller) return;

            appendMessage(
                "notice",
                error.name === "AbortError"
                    ? "AI request timed out. Try again."
                    : error.message
            );

            $("mnAIModel").textContent =
                "Original analytics remain available.";

        } finally {
            clearTimeout(timer);

            if (active === controller) {
                active = null;
                $("mnAskButton").disabled = !context;
                $("mnAskButton").textContent = "Ask AI";
            }
        }
    }

    $("mnNewChat").addEventListener("click", resetChat);

    $("mnQuestion").addEventListener("keydown", event => {
        if (event.key === "Enter") {
            event.preventDefault();
            ask();
        }
    });

    $("mnBudget").addEventListener("input", simulation);
    $("mnAskButton").addEventListener("click", ask);

    document.querySelectorAll("[data-mn-question]").forEach(button => {
        button.addEventListener("click", () => {
            $("mnQuestion").value = button.dataset.mnQuestion;
            ask();
        });
    });

    $("analyzeButton")?.closest("form")?.addEventListener("reset", () => {
        clear();
        $("mnAskButton").textContent = "Ask AI";
    });

    $("analyzeButton")?.closest("form")?.addEventListener("submit", () => {
        clear();
        $("mnAskButton").textContent = "Ask AI";
    });

    window.MarketNovaMarketingAI = {render};
})();
