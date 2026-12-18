
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    let busy = false;

    function el(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) node.textContent = text;
        if (className) node.className = className;

        return node;
    }

    function profile() {

        function offer(suffix) {

            return {
                description: $("description" + suffix).value.trim(),
                price: $("price" + suffix).value,
                delivery: $("delivery" + suffix).value
            };
        }

        return {
            product: $("product").value.trim(),
            audience: $("audience").value.trim(),
            country: $("country").value.trim(),
            currency: $("currency").value,
            offer_a: offer("A"),
            offer_b: offer("B"),
            feedback: $("feedback").value
        };
    }

    function money(value) {

        if (value === null) return "Not provided";

        return $("currency").value + " " +
            (value / 100).toLocaleString(
                undefined,
                {maximumFractionDigits: 2}
            );
    }

    function updateTotals() {

        for (const suffix of ["A", "B"]) {

            const p = $("price" + suffix);
            const d = $("delivery" + suffix);

            if (
                !p.value || !d.value ||
                !p.validity.valid || !d.validity.valid
            ) {

                $("total" + suffix).textContent = "Not provided";
                continue;
            }

            const amount =
                Math.round(Number(p.value) * 100) +
                Math.round(Number(d.value) * 100);

            $("total" + suffix).textContent = money(amount);
        }
    }

    function card(title, value) {

        const node = el("article", undefined, "metric");

        node.append(
            el("small", title),
            el("strong", String(value))
        );

        return node;
    }

    function decision(value) {

        return value === "A"
            ? "Leans toward Offer A"
            : value === "B"
            ? "Leans toward Offer B"
            : "Undecided";
    }

    function paragraph(parent, heading, value) {

        parent.append(
            el("h4", heading),
            el("p", value)
        );
    }

    function render(report) {

        $("results").hidden = false;

        $("summary").textContent = report.summary;

        $("preferences").replaceChildren(
            card("Simulated preference A",
                 report.simulated_preferences.A),
            card("Simulated preference B",
                 report.simulated_preferences.B),
            card("Undecided personas",
                 report.simulated_preferences.undecided)
        );

        $("model").textContent =
            "Engine: " + report.model;

        $("notice").textContent = report.notice;
        $("limitations").textContent = report.limitations;

        $("personas").replaceChildren();
        $("objections").replaceChildren();
        $("evidence").replaceChildren();

        const feedback = new Map(
            report.profile.feedback.map(
                item => [item.id, item.text]
            )
        );

        report.personas.forEach((persona, index) => {

            const panel = el("article", undefined, "persona");

            const avatar = el(
                "div",
                persona.name.split(/\s+/).slice(0, 2)
                    .map(word => word[0]).join("").toUpperCase(),
                "avatar"
            );

            panel.append(
                avatar,
                el("h3", persona.name),
                el("small", "Fictional customer persona"),
                el("p", persona.motivation),
                el(
                    "strong",
                    decision(persona.preference),
                    "preference " + persona.preference
                )
            );

            paragraph(panel, "Reaction to Offer A", persona.reaction_a);
            paragraph(panel, "Reaction to Offer B", persona.reaction_b);
            paragraph(panel, "Decision reasoning", persona.reason);

            if (persona.evidence_ids.length) {

                panel.append(el("h4", "AI-selected feedback evidence"));

                persona.evidence_ids.forEach(id => {

                    panel.append(
                        el(
                            "blockquote",
                            "Feedback #" + id + ": " + feedback.get(id)
                        )
                    );
                });

            } else {

                panel.append(
                    el(
                        "p",
                        "No specific feedback evidence linked. Hypothesis only.",
                        "muted"
                    )
                );
            }

            $("personas").append(panel);

            const row = el("article", undefined, "reversal");

            const problem = el("div", undefined, "objection");

            problem.append(
                el("small", persona.name),
                el("h3", "Potential objection"),
                el("p", persona.objection)
            );

            const solution = el("div", undefined, "improvement");

            solution.append(
                el("h3", "Improvement to test"),
                el("p", persona.improvement)
            );

            row.append(problem, solution);

            $("objections").append(row);
        });

        $("evidenceSection").hidden = feedback.size === 0;

        report.profile.feedback.forEach(item => {

            $("evidence").append(
                el(
                    "blockquote",
                    "#" + item.id + " ? " + item.text
                )
            );
        });

        $("results").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    async function run(action) {

        if (busy || !$("twinForm").reportValidity()) return;

        if (action === "ai" && !$("consent").checked) {

            $("status").textContent =
                "Confirm AI data-sharing permission first.";

            return;
        }

        busy = true;

        $("aiButton").disabled = true;
        $("baselineButton").disabled = true;

        $("status").textContent =
            "Simulating customer decision perspectives...";

        try {

            const response = await fetch(
                "/api/customer-decision-twin/" + action,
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
                    data.message || "Simulation unavailable."
                );
            }

            render(data.report);

            $("status").textContent =
                data.report.notice || "Customer simulation completed.";

        } catch (error) {

            $("status").textContent = error.message;

        } finally {

            busy = false;
            $("aiButton").disabled = false;
            $("baselineButton").disabled = false;
        }
    }

    for (const id of [
        "priceA", "deliveryA", "priceB", "deliveryB", "currency"
    ]) {

        $(id).addEventListener("input", updateTotals);
    }

    $("twinForm").addEventListener("submit", event => {

        event.preventDefault();
        run("ai");
    });

    $("baselineButton").addEventListener("click", () => {

        run("simulate");
    });

    $("revise").addEventListener("click", () => {

        $("twinForm").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

        $("descriptionA").focus({preventScroll: true});
    });

    updateTotals();

});
