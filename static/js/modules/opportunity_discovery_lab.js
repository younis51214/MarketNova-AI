
(() => {

    "use strict";

    const $ = id => document.getElementById(id);

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    ).content;

    let report = null;
    let selected = null;
    let shortlist = new Set();
    let busy = false;

    function el(tag, value, className) {

        const e = document.createElement(tag);

        if (value !== undefined) e.textContent = value;
        if (className) e.className = className;

        return e;
    }

    function setBusy(value) {

        busy = value;

        $("searchButton").disabled = value;
        $("validationButton").disabled = value;
    }

    async function request(action, payload) {

        const response = await fetch(
            "/api/opportunity-discovery/" + action,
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
                data.message || "Opportunity request failed."
            );
        }

        return data;
    }

    function sourceLink(source) {

        try {

            const url = new URL(source.url);

            if (
                !["http:", "https:"].includes(url.protocol)
                || url.username
                || url.password
            ) {

                return el("span", "Source link unavailable.");
            }

            const link = el("a", source.title);

            link.href = url.href;
            link.target = "_blank";
            link.rel = "noopener noreferrer";

            return link;

        } catch (error) {

            return el("span", "Source link unavailable.");
        }
    }

    function showDetail(item) {

        selected = item;

        $("detailPanel").hidden = false;

        $("detailTitle").textContent = item.title;

        $("detailModel").textContent =
            item.model_label + " | " + item.source_count
            + " research-linked sources";

        $("detailGap").textContent = item.gap;
        $("detailCustomer").textContent = item.customer;
        $("detailOffer").textContent = item.offer;
        $("detailConstraints").textContent = item.constraints;
        $("detailTest").textContent = item.validation_test;
        $("detailEntry").textContent = item.entry_step;

        $("detailEvidence").replaceChildren();

        item.evidence.forEach(entry => {

            const card = el(
                "article",
                undefined,
                "source-record"
            );

            card.append(
                el("p", entry.observation),
                sourceLink(entry.source)
            );

            if (entry.source.date) {

                card.append(
                    el(
                        "small",
                        "Reported source date: " + entry.source.date
                    )
                );
            }

            $("detailEvidence").append(card);
        });

        $("detailPanel").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    function renderComparison() {

        const container = $("comparison");

        container.replaceChildren();

        $("shortlistCount").textContent =
            shortlist.size + " / 3 selected";

        if (!shortlist.size) {

            container.append(
                el(
                    "p",
                    "Select opportunities from your search results.",
                    "muted"
                )
            );

            return;
        }

        const items = report.opportunities.filter(
            item => shortlist.has(item.id)
        );

        const wrapper = el("div", undefined, "comparison-wrap");
        const table = el("table", undefined, "comparison-table");

        const header = el("tr");

        header.append(el("th", "Comparison"));

        items.forEach(item => {
            header.append(el("th", item.title));
        });

        const thead = el("thead");
        thead.append(header);
        table.append(thead);

        const body = el("tbody");

        const rows = [
            ["Business model", item => item.model_label],
            [
                "Preference match",
                item => item.preference_match ? "Matches" : "Different model"
            ],
            [
                "Evidence coverage",
                item => item.source_count + " URLs / "
                    + item.domain_count + " source domains"
            ],
            ["Potential customer", item => item.customer],
            ["Market gap hypothesis", item => item.gap],
            ["Proposed offer", item => item.offer],
            ["Risks and unknowns", item => item.constraints],
            ["Validation experiment", item => item.validation_test],
            ["First investigation", item => item.entry_step]
        ];

        rows.forEach(([label, get]) => {

            const row = el("tr");

            row.append(el("th", label));

            items.forEach(item => {
                row.append(el("td", get(item)));
            });

            body.append(row);
        });

        table.append(body);
        wrapper.append(table);

        container.append(wrapper);
    }

    function renderCards() {

        const container = $("cards");

        container.replaceChildren();

        const filter = $("resultFilter").value;

        let items = report.opportunities;

        if (filter === "match") {

            items = items.filter(
                item => item.preference_match
            );

        } else if (filter === "shortlist") {

            items = items.filter(
                item => shortlist.has(item.id)
            );
        }

        if (!items.length) {

            const empty = el("section", undefined, "panel");

            empty.append(
                el("h3", "No matching opportunities")
            );

            if (!report.opportunities.length) {

                empty.append(el(
                    "p",
                    "Use these investigation steps to refine your search:",
                    "muted"
                ));

                const list = el("ul");

                report.checklist.forEach(step => {
                    list.append(el("li", step));
                });

                empty.append(list);
            }

            container.append(empty);

            return;
        }

        items.forEach(item => {

            const card = el(
                "article",
                undefined,
                "opportunity" +
                    (shortlist.has(item.id) ? " selected" : "")
            );

            const tags = el("div", undefined, "tags");

            tags.append(
                el("span", item.model_label, "tag")
            );

            if (item.preference_match) {

                tags.append(
                    el("span", "Preferences matched", "tag match")
                );
            }

            tags.append(
                el("span", "Opportunity hypothesis", "tag")
            );

            card.append(
                tags,
                el("h3", item.title),
                el("p", item.gap),
                el(
                    "p",
                    "Potential customer: " + item.customer
                ),
                el(
                    "p",
                    item.source_count + " linked sources / "
                    + item.domain_count + " domains",
                    "evidence-label"
                )
            );

            const buttons = el(
                "div",
                undefined,
                "card-buttons"
            );

            const details = el(
                "button",
                "Explore Opportunity",
                "primary"
            );

            details.type = "button";

            details.addEventListener("click", () => {
                showDetail(item);
            });

            const compare = el(
                "button",
                shortlist.has(item.id)
                    ? "Remove from Shortlist"
                    : "Add to Shortlist",
                "secondary"
            );

            compare.type = "button";

            compare.setAttribute(
                "aria-pressed",
                String(shortlist.has(item.id))
            );

            compare.addEventListener("click", () => {

                if (shortlist.has(item.id)) {

                    shortlist.delete(item.id);

                } else {

                    if (shortlist.size >= 3) {

                        alert("You can compare up to three opportunities.");

                        return;
                    }

                    shortlist.add(item.id);
                }

                renderCards();
                renderComparison();
            });

            buttons.append(details, compare);

            card.append(buttons);

            container.append(card);
        });
    }

    function render(data) {

        report = data.report;
        selected = null;
        shortlist.clear();

        $("results").hidden = false;
        $("detailPanel").hidden = true;

        $("resultFilter").value = "all";

        $("resultTitle").textContent =
            report.query + " - " + report.country;

        $("researchDetails").textContent =
            report.status
            + (report.model ? " | " + report.model : "");

        $("opportunityCount").textContent =
            report.opportunities.length;

        $("matchCount").textContent =
            report.matched_count;

        $("sourceCount").textContent =
            report.source_count;

        $("notice").hidden = !report.notice;
        $("notice").textContent = report.notice || "";

        $("limitations").textContent = report.limitations;

        renderCards();
        renderComparison();

        $("results").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    document.querySelectorAll(".example").forEach(button => {

        button.addEventListener("click", () => {

            $("query").value = button.dataset.query;

            if (!$("country").value.trim()) {

                $("country").value = "Pakistan";
            }

            $("query").focus();
        });
    });

    $("searchForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        setBusy(true);

        $("status").textContent =
            "Researching public markets and identifying source-linked "
            + "opportunity hypotheses. This may take some time.";

        try {

            const data = await request("search", {

                query: $("query").value,
                country: $("country").value,
                market: $("market").value,
                audience: $("audience").value,
                preferred_model: $("model").value,
                focus: $("focus").value,
                consent: $("consent").checked
            });

            render(data);

            $("status").textContent =
                data.report.status;

        } catch (error) {

            $("status").textContent = error.message;

        } finally {

            setBusy(false);
        }
    });

    $("resultFilter").addEventListener("change", () => {

        if (report) renderCards();
    });

    $("validateIdea").addEventListener("click", () => {

        if (!selected) return;

        $("experiment").value = selected.title;

        $("validationResults").hidden = true;

        $("validationLab").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    });

    $("validateForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        setBusy(true);

        $("validationStatus").textContent =
            "Evaluating submitted experiment results...";

        try {

            const data = await request("validate", {

                sample: Number($("sample").value),
                positive: Number($("positive").value),
                minimum: Number($("minimum").value),
                target: Number($("target").value)
            });

            const result = data.validation;

            $("validationResults").hidden = false;

            $("validationRate").textContent =
                result.rate + "%";

            $("validationBar").value =
                Number(result.rate);

            $("responseDetail").textContent =
                result.positive + " positive responses out of "
                + result.sample + " reported responses.";

            $("experimentResult").textContent =
                result.status;

            $("experimentExplanation").textContent =
                result.explanation;

            $("validationLimitations").textContent =
                result.limitations;

            $("validationStatus").textContent =
                "Experiment evidence evaluated.";

        } catch (error) {

            $("validationStatus").textContent = error.message;

        } finally {

            setBusy(false);
        }
    });

})();
