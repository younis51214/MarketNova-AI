
(() => {

    "use strict";

    const $ = id => document.getElementById(id);

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    ).content;

    let report = null;
    let token = null;
    let busy = false;
    let draftEdits = {};

    const recipes = {

        enquiry: {
            event: "enquiry",
            actions: ["reply"],
            condition: "always"
        },

        campaign: {
            event: "campaign",
            actions: ["email", "whatsapp", "social", "prompt"],
            condition: "always"
        },

        complaint: {
            event: "complaint",
            actions: ["reply"],
            condition: "always"
        },

        inactive: {
            event: "inactive",
            actions: ["followup", "email"],
            condition: "always"
        },

        cart: {
            event: "cart",
            actions: ["followup", "whatsapp"],
            condition: "always"
        },

        prompt: {
            event: "campaign",
            actions: ["prompt"],
            condition: "always"
        }
    };

    function el(tag, text, className) {

        const e = document.createElement(tag);

        if (text !== undefined) e.textContent = text;

        if (className) e.className = className;

        return e;
    }

    function setBusy(value) {

        busy = value;

        [
            "testButton",
            "runButton",
            "sample"
        ].forEach(id => {
            $(id).disabled = value;
        });

        document.querySelectorAll(".approve-button").forEach(
            button => { button.disabled = value; }
        );

        $("exportButton").disabled =
            value || !report || !Object.keys(report.approved).length;
    }

    async function request(action, payload) {

        const response = await fetch(
            "/api/marketing-workflows/" + action,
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
                data.message || "Workflow request failed."
            );
        }

        return data;
    }

    function updateFlow() {

        $("flowTrigger").textContent =
            $("trigger").selectedOptions[0].textContent;

        const condition = $("condition").value;

        $("keywordGroup").hidden = condition === "always";

        $("flowCondition").textContent =
            condition === "always"
                ? "Always continue"
                : (
                    condition === "contains"
                        ? "Contains: "
                        : "Does not contain: "
                ) + ($("keyword").value || "keyword");

        const actions = Array.from(
            document.querySelectorAll('[name="action"]:checked')
        ).map(input => input.parentElement.textContent.trim());

        $("flowActions").textContent =
            actions.length ? actions.join(" / ") : "No action selected";
    }

    function loadRecipe() {

        const recipe = recipes[$("recipe").value];

        if (!recipe) return;

        $("trigger").value = recipe.event;
        $("event").value = recipe.event;
        $("condition").value = recipe.condition;

        document.querySelectorAll('[name="action"]').forEach(input => {

            input.checked = recipe.actions.includes(input.value);
        });

        updateFlow();
    }

    function payload() {

        return {
            brand: $("brand").value,
            offer: $("offer").value,
            audience: $("audience").value,
            goal: $("goal").value,
            tone: $("tone").value,
            trigger: $("trigger").value,
            event: $("event").value,
            condition: $("condition").value,
            keyword: $("keyword").value,
            event_text: $("eventText").value,
            marketing_permission: $("marketingPermission").checked,
            ai: $("ai").checked,
            actions: Array.from(
                document.querySelectorAll('[name="action"]:checked')
            ).map(input => input.value)
        };
    }

    function renderTrace() {

        $("consoleEmpty").hidden = true;
        $("execution").hidden = false;

        $("executionMode").textContent =
            report.mode + (report.model ? " | " + report.model : "");

        $("intent").textContent = report.intent;

        $("notice").hidden = !report.notice;
        $("notice").textContent = report.notice || "";

        $("trace").replaceChildren();

        report.trace.forEach(item => {

            const row = el("article", undefined, "trace-row");

            const head = el("div", undefined, "trace-top");

            head.append(
                el("strong", item.step),
                el(
                    "span",
                    item.status,
                    "state " + item.status.toLowerCase()
                )
            );

            row.append(
                head,
                el("p", item.detail)
            );

            $("trace").append(row);
        });
    }

    async function approve(action, text) {

        if (busy || !token) return;

        setBusy(true);

        $("approvalStatus").textContent =
            "Recording internal draft approval...";

        try {

            const data = await request("approve", {
                token,
                action_id: action,
                content: text
            });

            report = data.report;
            token = data.token;

            renderTrace();
            renderDrafts();

            $("approvalStatus").textContent =
                "Draft approved internally. Nothing was sent externally.";

        } catch (error) {

            $("approvalStatus").textContent = error.message;

        } finally {

            setBusy(false);
        }
    }

    async function copyDraft(value, input) {

        try {

            if (navigator.clipboard && window.isSecureContext) {

                await navigator.clipboard.writeText(value);

            } else {

                input.focus();
                input.select();

                if (!document.execCommand("copy")) {

                    throw new Error("Copy unavailable.");
                }

                input.setSelectionRange(0, 0);
            }

            $("approvalStatus").textContent = "Approved draft copied.";

        } catch (error) {

            input.focus();
            input.select();

            $("approvalStatus").textContent =
                "Select Ctrl+C to copy the approved content.";
        }
    }

    function renderDrafts() {

        const actions = Object.entries(report.drafts);

        $("draftWorkspace").hidden = !actions.length;

        $("drafts").replaceChildren();

        $("draftCount").textContent =
            actions.length + " generated drafts";

        $("approvalCount").textContent =
            Object.keys(report.approved).length + " approved";

        $("exportButton").disabled =
            busy || !Object.keys(report.approved).length;

        actions.forEach(([action, draft]) => {

            const card = el("article", undefined, "draft");

            const head = el("div", undefined, "draft-head");

            const status = el("span");

            head.append(
                el("h3", draft.title),
                status
            );

            const textarea = el("textarea");

            textarea.rows = 8;
            textarea.maxLength = 2200;
            textarea.setAttribute("aria-label", draft.title);

            textarea.value =
                draftEdits[action] !== undefined
                    ? draftEdits[action]
                    : (
                        report.approved[action] !== undefined
                            ? report.approved[action]
                            : draft.text
                    );

            const buttons = el("div", undefined, "draft-buttons");

            const approveButton = el(
                "button",
                "Approve Draft",
                "primary approve-button"
            );

            approveButton.type = "button";
            approveButton.disabled = busy;

            const copyButton = el(
                "button",
                "Copy Approved Draft",
                "secondary"
            );

            copyButton.type = "button";

            function updateStatus() {

                const approved =
                    report.approved[action] !== undefined
                    && textarea.value.trim() === report.approved[action];

                status.textContent =
                    approved ? "Approved internally" : "Awaiting review";

                status.className =
                    approved ? "approved" : "pending";

                copyButton.disabled = !approved;
            }

            textarea.addEventListener("input", () => {

                draftEdits[action] = textarea.value;

                updateStatus();
            });

            approveButton.addEventListener("click", () => {

                draftEdits[action] = textarea.value.trim();

                approve(action, draftEdits[action]);
            });

            copyButton.addEventListener("click", () => {

                copyDraft(report.approved[action], textarea);
            });

            updateStatus();

            buttons.append(approveButton, copyButton);

            card.append(head, textarea, buttons);

            $("drafts").append(card);
        });
    }

    async function run(action) {

        if (busy) return;

        if (!$("workflowForm").reportValidity()) return;

        if (!$("eventText").value.trim()) {

            $("status").textContent = "Enter the incoming event details.";

            return;
        }

        const data = payload();

        if (!data.actions.length) {

            $("status").textContent = "Select at least one workflow action.";

            return;
        }

        setBusy(true);

        $("status").textContent =
            action === "test"
                ? "Testing trigger and condition rules..."
                : "Executing eligible marketing drafting actions...";

        try {

            const result = await request(action, data);

            report = result.report;
            token = result.token || null;

            draftEdits = {};

            renderTrace();
            renderDrafts();

            $("status").textContent = action === "test"
                ? "Workflow rule test completed."
                : "Workflow execution completed. Review the execution log.";

        } catch (error) {

            $("status").textContent = error.message;

        } finally {

            setBusy(false);
        }
    }

    $("recipe").addEventListener("change", loadRecipe);

    $("trigger").addEventListener("change", updateFlow);
    $("condition").addEventListener("change", updateFlow);
    $("keyword").addEventListener("input", updateFlow);

    document.querySelectorAll('[name="action"]').forEach(input => {

        input.addEventListener("change", updateFlow);
    });

    $("sample").addEventListener("click", () => {

        $("brand").value = "Lahore Clothing Co. - Example";

        $("offer").value =
            "An illustrative online clothing brand offering casual wear.";

        $("audience").value =
            "Customers interested in casual clothing";

        $("goal").value =
            "Prepare helpful customer enquiry responses.";

        $("recipe").value = "enquiry";

        loadRecipe();

        $("eventText").value =
            "Hello, could you tell me more about product "
            + "availability and clothing options?";

        $("marketingPermission").checked = false;

        $("ai").checked = false;

        $("status").textContent =
            "Fictional example loaded. Test or execute the workflow.";
    });

    $("testButton").addEventListener("click", () => run("test"));

    $("runButton").addEventListener("click", () => run("run"));

    $("workflowForm").addEventListener("submit", event => {

        event.preventDefault();

        run("run");
    });

    $("exportButton").addEventListener("click", () => {

        if (!report || busy) return;

        const parts = [
            "MARKETNOVA AI - APPROVED MARKETING DRAFTS",
            "Brand: " + report.brand,
            "Internal drafts only. Not sent or published."
        ];

        Object.entries(report.approved).forEach(([action, content]) => {

            parts.push(
                "\n" + report.drafts[action].title + "\n" + content
            );
        });

        if (parts.length <= 3) return;

        const blob = new Blob(
            [parts.join("\n\n")],
            {type: "text/plain;charset=utf-8"}
        );

        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = url;

        link.download = "MarketNova_Approved_Marketing_Drafts.txt";

        document.body.append(link);
        link.click();
        link.remove();

        setTimeout(() => URL.revokeObjectURL(url), 3000);
    });

    updateFlow();

})();
