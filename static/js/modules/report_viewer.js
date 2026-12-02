"use strict";

(() => {

    const MAX_ITEMS = 100;
    const MAX_DEPTH = 8;

    function create(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) {
            node.textContent = String(text);
        }

        if (className) {
            node.className = className;
        }

        return node;
    }

    function label(value) {

        return String(value)
            .replace(/[_-]+/g, " ")
            .replace(/\b\w/g, char => char.toUpperCase());
    }

    function format(value) {

        if (value === null || value === undefined) {
            return "Not available";
        }

        if (typeof value === "number") {

            return Number.isFinite(value)
                ? value.toLocaleString(undefined, {
                    maximumFractionDigits: 4
                })
                : "Not available";
        }

        if (typeof value === "boolean") {
            return value ? "Yes" : "No";
        }

        return String(value);
    }

    function isScalar(value) {

        return value === null ||
            typeof value !== "object";
    }

    function section(title) {

        const panel = create(
            "section", undefined, "rv-section"
        );

        panel.append(
            create("h3", title, "rv-section-title")
        );

        return panel;
    }

    function metricCards(metrics) {

        const grid = create(
            "div", undefined, "rv-metrics"
        );

        for (const [key, value] of
            Object.entries(metrics).slice(0, 24)) {

            if (!isScalar(value)) continue;

            const card = create(
                "div", undefined, "rv-metric"
            );

            card.append(
                create("span", label(key)),
                create("strong", format(value))
            );

            grid.append(card);
        }

        return grid;
    }

    function renderTable(rows) {

        const wrapper = create(
            "div", undefined, "rv-table-wrapper"
        );

        const table = create(
            "table", undefined, "rv-table"
        );

        const columns = [...new Set(
            rows.slice(0, MAX_ITEMS)
                .flatMap(row => Object.keys(row))
        )].slice(0, 20);

        const head = create("thead");
        const header = create("tr");

        for (const column of columns) {

            const th = create("th", label(column));

            th.scope = "col";

            header.append(th);
        }

        head.append(header);

        const body = create("tbody");

        for (const row of rows.slice(0, MAX_ITEMS)) {

            const tr = create("tr");

            for (const column of columns) {

                tr.append(
                    create("td", format(row[column]))
                );
            }

            body.append(tr);
        }

        table.append(head, body);
        wrapper.append(table);

        if (rows.length > MAX_ITEMS) {

            wrapper.append(
                create(
                    "p",
                    `Showing ${MAX_ITEMS} of ${rows.length} rows.`,
                    "rv-note"
                )
            );
        }

        return wrapper;
    }

    function renderValue(value, depth = 0) {

        if (depth >= MAX_DEPTH) {

            return create(
                "p",
                "Additional details available in JSON view.",
                "rv-note"
            );
        }

        if (isScalar(value)) {
            return create("p", format(value), "rv-value");
        }

        if (Array.isArray(value)) {

            if (!value.length) {
                return create("p", "No items recorded.", "rv-note");
            }

            const tabular = value.every(item =>
                item !== null &&
                typeof item === "object" &&
                !Array.isArray(item) &&
                Object.values(item).every(isScalar)
            );

            if (tabular) {
                return renderTable(value);
            }

            const list = create(
                "div", undefined, "rv-list"
            );

            for (const item of value.slice(0, MAX_ITEMS)) {

                const block = create(
                    "div", undefined, "rv-list-item"
                );

                block.append(
                    renderValue(item, depth + 1)
                );

                list.append(block);
            }

            if (value.length > MAX_ITEMS) {

                list.append(
                    create(
                        "p",
                        "Additional items available in JSON view.",
                        "rv-note"
                    )
                );
            }

            return list;
        }

        const container = create(
            "div", undefined, "rv-object"
        );

        const entries = Object.entries(value);

        for (const [key, item] of entries.slice(0, MAX_ITEMS)) {

            const block = create(
                "div", undefined, "rv-field"
            );

            block.append(
                create("h4", label(key)),
                renderValue(item, depth + 1)
            );

            container.append(block);
        }

        if (entries.length > MAX_ITEMS) {

            container.append(
                create(
                    "p",
                    "Additional fields available in JSON view.",
                    "rv-note"
                )
            );
        }

        return container;
    }

    function render(container, analysis, result) {

        if (!container || !analysis ||
            !result || typeof result !== "object") {

            throw new Error("Invalid report information.");
        }

        container.replaceChildren();

        const report = create(
            "article", undefined, "rv-report"
        );

        const header = create(
            "header", undefined, "rv-header"
        );

        const logo = create("img");

        logo.src = "/static/images/logo.svg";
        logo.alt = "MarketNova AI";
        logo.className = "rv-logo";

        header.append(
            logo,
            create("span", "SAVED ANALYSIS REPORT", "rv-eyebrow"),
            create("h2", analysis.title || "Analysis Report"),
            create("p", "Intelligence Beyond Data")
        );

        const date = new Date(analysis.created_at);

        const dateText = Number.isNaN(date.getTime())
            ? "Date unavailable"
            : date.toLocaleString();

        header.append(
            create(
                "p",
                label(analysis.feature || "Analysis") +
                " | " + dateText,
                "rv-note"
            )
        );

        const toolbar = create(
            "div", undefined, "rv-toolbar"
        );

        const print = create(
            "button", "Print / Save PDF", "rv-button"
        );

        const toggle = create(
            "button", "View JSON", "rv-button"
        );

        print.type = "button";
        toggle.type = "button";

        toggle.setAttribute("aria-expanded", "false");

        toolbar.append(print, toggle);

        const content = create(
            "div", undefined, "rv-content"
        );

        const raw = create(
            "pre",
            JSON.stringify(result, null, 2),
            "history-result rv-raw"
        );

        raw.hidden = true;

        toggle.addEventListener("click", () => {

            raw.hidden = !raw.hidden;

            content.hidden = !raw.hidden;

            toggle.textContent = raw.hidden
                ? "View JSON"
                : "View Report";

            toggle.setAttribute(
                "aria-expanded",
                String(!raw.hidden)
            );
        });

        print.addEventListener("click", () => {

            raw.hidden = true;
            content.hidden = false;

            toggle.textContent = "View JSON";

            toggle.setAttribute("aria-expanded", "false");

            document.body.classList.add("rv-print-mode");

            try {

                window.print();

            } finally {

                document.body.classList.remove("rv-print-mode");
            }
        });

        const metrics =
            result.metrics ||
            result.summary ||
            result.prediction;

        if (metrics &&
            typeof metrics === "object" &&
            !Array.isArray(metrics)) {

            const cards = metricCards(metrics);

            if (cards.childElementCount) {

                const panel = section("Key Performance Indicators");

                panel.append(cards);
                content.append(panel);
            }
        }

        const priority = [

            "dataset",
            "summary",
            "metrics",
            "health",
            "prediction",
            "trend",
            "findings",
            "recommendations",
            "insights",
            "content",
            "statistics",
            "limitations"
        ];

        const ignored = new Set([
            "success",
            "history"
        ]);

        const keys = [...new Set([
            ...priority,
            ...Object.keys(result)
        ])];

        for (const key of keys) {

            if (ignored.has(key)) continue;

            if (!Object.prototype.hasOwnProperty.call(result, key)) {
                continue;
            }

            const panel = section(label(key));

            panel.append(renderValue(result[key]));

            content.append(panel);
        }

        const footer = create(
            "footer",
            "MarketNova AI | Private saved analysis",
            "rv-footer"
        );

        report.append(
            header,
            toolbar,
            content,
            raw,
            footer
        );

        container.append(report);
    }

    window.MarketNovaReportViewer = Object.freeze({
        render
    });

})();