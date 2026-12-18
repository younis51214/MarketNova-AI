
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    let report = null;
    let history = [];
    let busy = false;

    function element(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) node.textContent = text;
        if (className) node.className = className;

        return node;
    }

    function profile() {

        return {
            concern: $("concern").value.trim(),
            currency: $("currency").value,
            expected: $("expected").value,
            received: $("received").value,
            confirmed: $("confirmed").checked,
            entries: [...$("entries").children].map(row => ({
                label: row.querySelector(".entry-label").value,
                category: row.querySelector(".entry-category").value,
                amount: row.querySelector(".entry-amount").value
            }))
        };
    }

    async function request(action, data) {

        const token = document.querySelector(
            'meta[name="csrf-token"]'
        ).content;

        const response = await fetch(
            "/api/revenue-investigator/" + action,
            {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": token
                },
                body: JSON.stringify(data)
            }
        );

        const result = await response.json().catch(() => ({}));

        if (!response.ok || !result.success) {

            throw new Error(
                result.message || "Investigation unavailable."
            );
        }

        return result;
    }

    function money(amount) {

        return amount === null
            ? "Not provided"
            : report.currency + " " + (amount / 100).toLocaleString(
                undefined,
                {maximumFractionDigits: 2}
            );
    }

    function card(title, value) {

        const box = element("article", undefined, "metric");

        box.append(
            element("small", title),
            element("strong", value)
        );

        return box;
    }

    function scenario() {

        if (!report || report.gap === null) return;

        const percent = Number($("rate").value);

        $("percent").textContent = percent + "%";

        $("scenario").replaceChildren(
            card(
                "Potential additional collections",
                money(Math.round(
                    report.totals.outstanding * percent / 100
                ))
            ),
            card(
                "Hypothetical future reductions prevented",
                money(Math.round(
                    report.totals.reduction * percent / 100
                ))
            )
        );
    }

    function render(data) {

        report = data;

        $("results").hidden = false;

        $("summary").replaceChildren(
            card("Expected order value", money(report.expected)),
            card("Actual cash collected", money(report.received)),
            card("Cash collection gap", money(report.gap))
        );

        const flow = $("flow");

        flow.replaceChildren();

        if (report.gap === null) {

            flow.append(element(
                "p",
                "Add comparable revenue amounts to calculate the money trail."
            ));

        } else {

            const categories = [
                ["Confirmed reductions", report.totals.reduction],
                ["Outstanding collections", report.totals.outstanding],
                ["Unverified differences", report.totals.uncertain],
                ["Unclassified gap", report.unexplained]
            ];

            categories.forEach(([title, value]) => {

                const box = element("div", undefined, "flow-row");

                const heading = element("div", undefined, "heading");

                heading.append(
                    element("span", title),
                    element("strong", money(value))
                );

                const bar = element("progress");

                bar.max = Math.max(report.gap, 1);
                bar.value = value;

                box.append(heading, bar);
                flow.append(box);
            });

            if (report.excess > 0) {

                flow.append(element(
                    "p",
                    "Collected cash exceeds the expected amount by "
                    + money(report.excess)
                    + ". Check reporting periods and records."
                ));
            }

            report.entries.forEach(entry => {

                flow.append(element(
                    "p",
                    entry.label + " ? " + money(entry.amount)
                ));
            });
        }

        $("actions").replaceChildren();

        report.actions.forEach(action => {

            const item = element("article", undefined, "action");

            item.append(
                element("h3", action.title),
                element("p", action.detail)
            );

            $("actions").append(item);
        });

        $("limitations").textContent = report.limitations;

        $("simulator").hidden = report.gap === null;

        scenario();

        $("results").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    $("addEntry").addEventListener("click", () => {

        if ($("entries").children.length >= 10) return;

        const row = $("entryTemplate").content.firstElementChild.cloneNode(true);

        row.querySelector(".remove").addEventListener("click", () => {
            row.remove();
        });

        $("entries").append(row);
    });

    $("rate").addEventListener("input", scenario);

    $("investigationForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        busy = true;
        $("scanButton").disabled = true;
        $("status").textContent = "Investigating revenue evidence...";

        try {

            const response = await request("scan", {
                profile: profile()
            });

            render(response.report);

            $("status").textContent = "Investigation completed.";

        } catch (error) {

            $("status").textContent = error.message;

        } finally {

            busy = false;
            $("scanButton").disabled = false;
        }
    });

    function message(role, text) {

        const node = element("p", text, role);

        $("conversation").append(node);

        $("conversation").scrollTop =
            $("conversation").scrollHeight;
    }

    $("chatForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        if (!$("consent").checked) {

            $("chatStatus").textContent =
                "Confirm permission to use the AI provider.";

            return;
        }

        if (!$("investigationForm").reportValidity()) return;

        const question = $("question").value.trim();

        if (!question) return;

        busy = true;

        $("askButton").disabled = true;
        $("newChat").disabled = true;

        message("user", question);

        $("chatStatus").textContent = "Investigating possible causes...";

        try {

            const response = await request("chat", {

                profile: profile(),
                question,
                history: history.slice(-6),
                consent: true
            });

            const answer = response.answer.text;

            message("assistant", answer);

            history.push(
                {role: "user", text: question},
                {role: "assistant", text: answer.slice(0, 1200)}
            );

            history = history.slice(-6);

            $("question").value = "";

            $("chatStatus").textContent =
                response.answer.model
                + " | AI interpretation; verify against records.";

        } catch (error) {

            message("assistant", error.message);
            $("chatStatus").textContent = "Investigation request unavailable.";

        } finally {

            busy = false;
            $("askButton").disabled = false;
            $("newChat").disabled = false;
        }
    });

    $("newChat").addEventListener("click", () => {

        if (busy) return;

        history = [];

        $("conversation").replaceChildren(
            element(
                "p",
                "Tell me which revenue problem you want to investigate.",
                "assistant"
            )
        );

        $("chatStatus").textContent = "";
    });

});
