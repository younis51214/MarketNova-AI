
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    let current = null;
    let token = null;
    let busy = false;

    const speedHistory = new Map();

    function el(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) node.textContent = text;
        if (className) node.className = className;

        return node;
    }

    async function request(action, payload) {

        const response = await fetch(
            "/api/seo-command/" + action,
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
                data.message || "SEO request unavailable."
            );
        }

        return data;
    }

    async function execute(button, status, callback) {

        if (busy) return;

        busy = true;
        $(button).disabled = true;

        $(status).textContent = "Processing request...";

        try {

            await callback();

        } catch (error) {

            $(status).textContent = error.message;

        } finally {

            busy = false;
            $(button).disabled = false;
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

    function escapeHTML(text) {

        return text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    function snippet() {

        const title = $("snippetTitle").value;
        const description = $("snippetDescription").value;

        $("previewTitle").textContent = title || "Page title";
        $("previewDescription").textContent = description;

        $("snippetCode").textContent =
            "<title>" + escapeHTML(title) + "</title>\n" +
            '<meta name="description" content="' +
            escapeHTML(description) + '">';
    }

    function renderSuggestions(result) {

        $("snippetTitle").value = result.title || "";
        $("snippetDescription").value = result.description || "";

        snippet();

        $("aiModel").textContent = "Source: " + result.model;

        $("fixes").replaceChildren();

        result.fixes.forEach(item => {

            $("fixes").append(
                el("p", item, "fix-card")
            );
        });

        $("keywords").replaceChildren();

        result.keywords.forEach(item => {

            const row = el("div", undefined, "keyword-row");

            row.append(
                el("strong", item.term),
                el("small", item.intent)
            );

            $("keywords").append(row);
        });

        if (!result.keywords.length) {

            $("keywords").append(
                el("p", "Run AI assistance for keyword ideas.", "muted")
            );
        }
    }

    function renderAudit(report) {

        $("auditResults").hidden = false;

        $("scannedUrl").textContent = report.url;
        $("previewUrl").textContent = report.url;

        $("scanTime").textContent =
            "Scanned: " + new Date(report.generated_at).toLocaleString();

        $("limitations").textContent = report.limitations;

        $("auditCards").replaceChildren(
            card("Checks passed", report.counts.pass),
            card("Requires review", report.counts.review),
            card("Informational checks", report.counts.info)
        );

        $("comparison").replaceChildren();
        $("comparison").hidden = true;

        if (current && current.url === report.url) {

            const old = new Map(
                current.checks.map(item => [item.key, item.status])
            );

            const changes = report.checks.filter(
                item => old.get(item.key) !== item.status
            );

            $("comparison").hidden = false;

            $("comparison").append(
                el("h3", "Before / After Comparison"),
                el(
                    "p",
                    "Review checks: " + current.counts.review
                    + " ? " + report.counts.review
                )
            );

            if (!changes.length) {

                $("comparison").append(
                    el("p", "No check-status changes detected.")
                );
            }

            changes.forEach(item => {

                $("comparison").append(
                    el(
                        "p",
                        item.name + ": " + old.get(item.key)
                        + " ? " + item.status
                    )
                );
            });
        }

        current = report;

        $("checks").replaceChildren();

        report.checks.forEach(item => {

            const row = el("details", undefined, "seo-check");

            row.open = item.status === "review";

            const head = el("summary");

            head.append(
                el("strong", item.name),
                el(
                    "span",
                    item.status === "pass" ? "Observed"
                    : item.status === "review" ? "Review"
                    : "Information",
                    "status-pill " + item.status
                )
            );

            row.append(
                head,
                el("h4", "Observed evidence"),
                el("p", item.evidence),
                el("h4", "Recommended action"),
                el("p", item.action)
            );

            $("checks").append(row);
        });

        $("headings").replaceChildren();

        report.headings.forEach(item => {

            $("headings").append(
                el("p", item.tag.toUpperCase() + " ? " + item.text)
            );
        });

        if (!report.headings.length) {

            $("headings").append(
                el("p", "No H1/H2 heading text captured.")
            );
        }

        $("redirects").replaceChildren();

        report.redirects.forEach(item => {

            $("redirects").append(
                el(
                    "p",
                    "HTTP " + item.status + ": "
                    + item.from + " ? " + item.to
                )
            );
        });

        renderSuggestions(report.suggestions);

        $("aiStatus").textContent = "";

        $("auditResults").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    function renderSpeed(result) {

        $("speedResults").hidden = false;

        $("speedSource").textContent =
            result.source + " | " + result.strategy
            + " | " + (result.url || "URL unavailable");

        $("speedScores").replaceChildren();

        for (const [key, value] of Object.entries(result.scores)) {

            const node = el("article", undefined, "metric score");

            node.append(
                el("small", key.replace("-", " ").toUpperCase()),
                el(
                    "strong",
                    value === null ? "Unavailable" : value + "/100"
                )
            );

            if (value !== null) {

                const bar = el("progress");

                bar.max = 100;
                bar.value = value;

                node.append(bar);
            }

            $("speedScores").append(node);
        }

        $("speedComparison").replaceChildren();

        if (result.url) {

            const key = result.url + "|" + result.strategy;

            const previous = speedHistory.get(key);

            if (previous) {

                $("speedComparison").append(
                    el("h3", "Performance Comparison")
                );

                for (const name of Object.keys(result.scores)) {

                    $("speedComparison").append(
                        el(
                            "p",
                            name + ": "
                            + (previous[name] ?? "Unavailable")
                            + " ? "
                            + (result.scores[name] ?? "Unavailable")
                        )
                    );
                }
            }

            speedHistory.set(key, {...result.scores});
        }

        $("speedMetrics").replaceChildren();

        for (const [name, value] of Object.entries(result.metrics)) {

            $("speedMetrics").append(card(name, value));
        }

        $("speedOpportunities").replaceChildren();

        result.opportunities.forEach(item => {

            $("speedOpportunities").append(
                el(
                    "p",
                    item.title + (item.display ? " ? " + item.display : ""),
                    "fix-card"
                )
            );
        });

        if (!result.opportunities.length) {

            $("speedOpportunities").append(
                el("p", "No opportunity rows returned in this response.")
            );
        }

        $("speedResults").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    $("scanForm").addEventListener("submit", event => {

        event.preventDefault();

        execute("scanButton", "status", async () => {

            const data = await request("scan", {
                url: $("url").value
            });

            token = data.token;

            renderAudit(data.report);

            $("status").textContent = "Website audit completed.";
        });
    });

    $("speedButton").addEventListener("click", () => {

        if (!$("scanForm").reportValidity()) return;

        execute("speedButton", "status", async () => {

            const data = await request("performance", {
                url: $("url").value,
                strategy: $("strategy").value
            });

            renderSpeed(data.result);

            $("status").textContent = "Google Lighthouse measurements received.";
        });
    });

    $("assistButton").addEventListener("click", () => {

        if (!$("aiConsent").checked) {

            $("aiStatus").textContent = "Confirm AI processing permission.";

            return;
        }

        execute("assistButton", "aiStatus", async () => {

            const data = await request("assist", {
                token,
                keyword: $("targetKeyword").value.trim(),
                consent: true
            });

            renderSuggestions(data.result);

            $("aiStatus").textContent =
                data.result.notice || "AI SEO suggestions ready.";
        });
    });

    $("researchButton").addEventListener("click", () => {

        if (!$("researchConsent").checked) {

            $("researchStatus").textContent =
                "Confirm public AI research permission.";

            return;
        }

        execute("researchButton", "researchStatus", async () => {

            const data = await request("research", {
                keyword: $("researchKeyword").value.trim(),
                country: $("researchCountry").value.trim(),
                consent: true
            });

            $("researchText").hidden = false;

            $("researchText").textContent = data.result.text;

            $("researchSources").replaceChildren(
                el("h3", "Source URLs returned by research")
            );

            data.result.sources.forEach(url => {

                $("researchSources").append(
                    el("p", url)
                );
            });

            $("researchSources").append(
                el("p", data.result.limitations, "muted")
            );

            $("researchStatus").textContent =
                "Research returned by " + data.result.model;
        });
    });

    $("snippetTitle").addEventListener("input", snippet);
    $("snippetDescription").addEventListener("input", snippet);

    $("copyCode").addEventListener("click", async () => {

        try {

            await navigator.clipboard.writeText(
                $("snippetCode").textContent
            );

            $("copyStatus").textContent = "HTML copied.";

        } catch (error) {

            $("copyStatus").textContent =
                "Clipboard unavailable. Select and copy the HTML manually.";
        }
    });

});
