
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    let busy = false;
    let selected = null;

    try {

        const regions = new Intl.DisplayNames(
            ["en"],
            {type: "region"}
        );

        const options = Array.from($("country").options);

        options.forEach(option => {
            option.textContent = regions.of(option.value);
        });

        options.sort((a, b) =>
            a.textContent.localeCompare(b.textContent)
        );

        $("country").replaceChildren(...options);
        $("country").value = "PK";

    } catch (_) {
        // ISO country codes remain available.
    }

    function el(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined && text !== null) {
            node.textContent = text;
        }

        if (className) {
            node.className = className;
        }

        return node;
    }

    function source(url, title = "View reported source") {

        const link = el("a", title, "source-link");

        try {

            const parsed = new URL(url);

            if (["https:", "http:"].includes(parsed.protocol)) {

                link.href = parsed.href;
                link.target = "_blank";
                link.rel = "noopener noreferrer";

                return link;
            }

        } catch (_) {}

        return el("span", "Source unavailable.");
    }

    function money(value, currency) {

        const number = Number(value);

        if (!Number.isFinite(number)) {
            return "Not publicly disclosed";
        }

        return new Intl.NumberFormat("en", {
            style: "currency",
            currency,
            maximumFractionDigits: 2
        }).format(number);
    }

    function status(message, error = false) {

        $("status").textContent = message;

        $("status").classList.toggle("error", error);
    }

    function setBusy(value) {

        busy = value;

        $("searchButton").disabled = value;

        $("competitorGrid")
            .querySelectorAll("button")
            .forEach(button => {
                button.disabled = value;
            });
    }

    async function request(action, payload) {

        const response = await fetch(
            "/api/market-competitors/" + action,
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
                data.message ||
                "Research unavailable. Please refresh and try again."
            );
        }

        return data;
    }

    function list(id, values) {

        const container = $(id);

        container.replaceChildren();

        if (!values.length) {

            container.append(
                el("li", "Insufficient public information.")
            );

            return;
        }

        values.forEach(value => {
            container.append(el("li", value));
        });
    }

    function tags(container, values) {

        container.replaceChildren();

        values.forEach(value => {
            container.append(el("span", value, "category-tag"));
        });
    }

    function graph(id, x, y, title, color) {

        if (!window.Plotly) {

            $(id).textContent =
                "Chart unavailable. Values are shown in the report.";

            return;
        }

        Plotly.react(
            $(id),
            [{
                x,
                y,
                type: "bar",
                marker: {color}
            }],
            {
                height: 320,
                paper_bgcolor: "transparent",
                plot_bgcolor: "transparent",
                font: {color: "#c0d0e7"},
                margin: {l: 65, r: 15, t: 15, b: 80},
                xaxis: {
                    automargin: true,
                    tickangle: -20
                },
                yaxis: {
                    title,
                    rangemode: "tozero",
                    gridcolor: "#27374b"
                }
            },
            {
                responsive: true,
                displayModeBar: false
            }
        );
    }

    function renderDiscovery(data) {

        $("marketOverview").textContent = data.overview;

        $("discoveryLimits").textContent = data.limitations;

        const grid = $("competitorGrid");

        grid.replaceChildren();

        data.competitors.forEach(competitor => {

            const card = el("article", undefined, "competitor-card");

            const categoryList = el(
                "div",
                undefined,
                "category-list"
            );

            tags(categoryList, competitor.categories);

            const avatar = el(
                "div",
                competitor.name.trim().slice(0, 2).toUpperCase(),
                "brand-avatar"
            );

            const button = el(
                "button",
                "View Intelligence Profile"
            );

            button.type = "button";

            button.addEventListener("click", () =>
                openProfile(competitor)
            );

            card.append(
                avatar,
                el("h2", competitor.name),
                source(competitor.website, "Reported official website"),
                el("p", competitor.description),
                el("p", competitor.positioning),
                categoryList,
                source(competitor.source, "Research evidence"),
                button
            );

            grid.append(card);
        });

        if (!data.competitors.length) {

            grid.append(el(
                "p",
                "No sufficiently documented competitors returned. " +
                "Try a more specific business category."
            ));
        }

        $("discovery").hidden = false;
    }

    function renderProfile(data, generatedAt) {

        selected = data;

        $("profile").hidden = false;

        $("brandName").textContent = data.name;

        $("brandWebsite").replaceChildren(
            source(data.website, "Reported official website")
        );

        $("brandOverview").textContent =
            data.overview || "Limited public information.";

        $("positioning").textContent = data.positioning;

        tags($("categories"), data.categories);

        const products = $("products");

        products.replaceChildren();

        data.products.forEach(product => {

            const card = el("article", undefined, "product-row");

            card.append(
                el("strong", product.name),
                el(
                    "div",
                    product.price !== null
                        ? money(product.price, product.currency)
                        : "Price unavailable",
                    "product-price"
                ),
                source(product.source, "View product source")
            );

            products.append(card);
        });

        if (!data.products.length) {

            products.append(el(
                "p",
                "No sufficiently sourced product listings returned."
            ));
        }

        const priced = data.products.filter(product =>
            product.price !== null && product.currency
        );

        const currency = priced[0]?.currency;

        const comparable = priced.filter(product =>
            product.currency === currency
        );

        $("priceChart").replaceChildren();

        if (comparable.length >= 2) {

            graph(
                "priceChart",
                comparable.map(product =>
                    product.name.slice(0, 35)
                ),
                comparable.map(product => Number(product.price)),
                currency,
                "#37bbdc"
            );

            $("priceNote").textContent =
                "Selected listed prices in " + currency +
                ". Different product categories may not be directly comparable.";

        } else {

            $("priceNote").textContent =
                "Insufficient same-currency product prices for a chart.";
        }

        const popular = $("popularProducts");

        popular.replaceChildren();

        data.popular_products.forEach(product => {

            const card = el("article", undefined, "competitor-card");

            card.append(
                el("h3", product.name),
                el("p", product.evidence),
                source(product.source)
            );

            popular.append(card);
        });

        if (!data.popular_products.length) {

            popular.append(el(
                "p",
                "Public bestseller or popularity evidence unavailable."
            ));
        }

        const revenue = $("revenue");

        revenue.replaceChildren();

        $("comparison").hidden = true;
        $("comparison").open = false;
        $("ownRevenue").value = "";
        $("samePeriod").checked = false;
        $("comparisonResult").textContent = "";
        $("revenueChart").replaceChildren();

        if (data.revenue) {

            const finance = data.revenue;

            revenue.append(
                el(
                    "div",
                    money(finance.amount, finance.currency),
                    "revenue-value"
                ),
                el("p", "Reported entity: " + finance.entity),
                el("p", "Reporting period: " + finance.period),
                el("p", "Revenue scope: " + finance.scope),
                source(
                    finance.source,
                    "Review reported financial disclosure"
                ),
                el(
                    "p",
                    "AI-extracted public figure; verify the original report.",
                    "muted"
                )
            );

            if (finance.scope !== "Parent group") {

                $("comparison").hidden = false;

                $("comparePeriod").textContent =
                    finance.period + " | " + finance.currency;

            } else {

                revenue.append(el(
                    "p",
                    "Parent-group revenue is not the selected brand's standalone revenue.",
                    "muted"
                ));
            }

        } else {

            revenue.append(
                el(
                    "h3",
                    "Public revenue disclosure not found"
                ),
                el(
                    "p",
                    "No sufficiently documented revenue figure was returned. " +
                    "Private revenue and profit are not estimated."
                )
            );
        }

        $("feedback").replaceChildren();

        if (data.customer_feedback) {

            $("feedback").append(
                el("p", data.customer_feedback.summary),
                source(data.customer_feedback.source)
            );

        } else {

            $("feedback").append(el(
                "p",
                "No sufficiently sourced customer feedback returned."
            ));
        }

        list("channels", data.channels);
        list("strengths", data.strengths);
        list("weaknesses", data.weaknesses);
        list("opportunities", data.opportunities);

        const sources = $("sources");

        sources.replaceChildren();

        data.sources.forEach(item => {

            const card = el("article", undefined, "evidence-row");

            card.append(
                source(
                    item.url,
                    item.title || "Public research source"
                ),
                el("p", item.evidence)
            );

            sources.append(card);
        });

        if (!data.sources.length) {

            sources.append(el(
                "p",
                "No additional research source references returned."
            ));
        }

        $("limitations").textContent = data.limitations;

        $("model").textContent =
            `Model: ${data.model} | Report generated: ${generatedAt}`;

        $("profile").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    async function openProfile(competitor) {

        if (busy) return;

        setBusy(true);

        $("profile").hidden = true;

        status("Researching " + competitor.name + " in detail...");

        $("status").scrollIntoView({
            behavior: "smooth",
            block: "center"
        });

        try {

            const data = await request(
                "profile",
                {token: competitor.token}
            );

            renderProfile(data.report, data.generated_at);

            status("Competitor intelligence profile completed.");

        } catch (error) {

            status(error.message, true);

        } finally {

            setBusy(false);
        }
    }

    $("searchForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        setBusy(true);

        $("discovery").hidden = true;
        $("profile").hidden = true;

        status("Searching public market sources for relevant competitors...");

        try {

            const data = await request("discover", {
                query: $("query").value.trim(),
                country: $("country").value
            });

            renderDiscovery(data.report);

            status(
                data.report.competitors.length +
                " competitors returned through public web research."
            );

        } catch (error) {

            status(error.message, true);

        } finally {

            setBusy(false);
        }
    });

    $("closeProfile").addEventListener("click", () => {

        $("profile").hidden = true;

        $("discovery").scrollIntoView({
            behavior: "smooth"
        });
    });

    $("compareButton").addEventListener("click", () => {

        const revenue = selected?.revenue;

        const own = $("ownRevenue").valueAsNumber;

        if (
            !revenue
            || revenue.scope === "Parent group"
            || !Number.isFinite(own)
            || own < 0
            || own > 1e15
            || !$("samePeriod").checked
        ) {

            $("comparisonResult").textContent =
                "Enter valid revenue and confirm the same period and currency.";

            return;
        }

        const competitor = Number(revenue.amount);

        const difference = own - competitor;

        $("comparisonResult").textContent =
            "Revenue difference: " +
            money(Math.abs(difference), revenue.currency) +
            (
                difference > 0
                    ? " higher for your business."
                    : difference < 0
                        ? " higher for the reported competitor."
                        : ". Both revenues are equal."
            ) +
            " Revenue alone does not measure profitability.";

        graph(
            "revenueChart",
            ["Your business", revenue.entity],
            [own, competitor],
            revenue.currency,
            ["#37c5e0", "#8c6dfb"]
        );
    });

});
