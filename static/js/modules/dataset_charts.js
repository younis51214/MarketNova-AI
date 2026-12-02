/* MARKETNOVA AI - INTERACTIVE CHART ENGINE */

"use strict";

window.MarketNovaCharts = (() => {

    const chartTitles = Object.freeze({
        missing_values: "Missing Values Analysis",
        histogram: "Data Distribution",
        box_plot: "Outlier Analysis",
        line_chart: "Trend Analysis",
        pie_chart: "Category Distribution",
        bar_chart: "Comparative Analysis",
        scatter_plot: "Relationship Analysis",
        correlation_heatmap: "Correlation Heatmap"
    });

    const allowedTypes = new Set([
        "bar",
        "scatter",
        "histogram",
        "box",
        "pie",
        "heatmap"
    ]);

    function clear(container) {

        if (!container) return;

        if (window.Plotly) {
            container.querySelectorAll(".mn-chart-plot")
                .forEach(plot => Plotly.purge(plot));
        }

        container.replaceChildren();
    }

    function message(container, text) {

        const element = document.createElement("p");

        element.className = "mn-chart-message";

        element.textContent = text;

        container.appendChild(element);
    }

    async function render(container, charts) {

        if (!container) return;

        clear(container);

        if (!window.Plotly) {
            message(container, "Chart library unavailable.");
            return;
        }

        if (!charts || typeof charts !== "object") {
            message(container, "No chart data available.");
            return;
        }

        const grid = document.createElement("div");

        grid.className = "mn-chart-grid";

        container.appendChild(grid);

        let count = 0;

        for (const [key, raw] of Object.entries(charts)) {

            if (!Object.hasOwn(chartTitles, key)) continue;

            try {

                const figure = typeof raw === "string"
                    ? JSON.parse(raw)
                    : raw;

                if (!figure || !Array.isArray(figure.data)) {
                    continue;
                }

                if (!figure.data.length) continue;

                if (!figure.data.every(trace =>
                    trace && allowedTypes.has(
                        trace.type || "scatter"
                    )
                )) continue;

                const card = document.createElement("article");

                card.className = "mn-chart-card";

                const title = document.createElement("h3");

                title.textContent = chartTitles[key];

                const plot = document.createElement("div");

                plot.className = "mn-chart-plot";

                card.append(title, plot);

                grid.appendChild(card);

                const layout = {

                    ...figure.layout,

                    title: { text: "" },

                    autosize: true,

                    width: undefined,

                    height: 340,

                    paper_bgcolor: "transparent",

                    plot_bgcolor: "transparent",

                    font: {
                        color: "#cbd5e1",
                        family: "Arial, sans-serif"
                    },

                    margin: {
                        l: 60,
                        r: 25,
                        t: 25,
                        b: 60
                    },

                    hoverlabel: {
                        bgcolor: "#1e293b",
                        font: { color: "#ffffff" }
                    }
                };

                await Plotly.newPlot(
                    plot,
                    figure.data,
                    layout,
                    {
                        responsive: true,
                        displaylogo: false,
                        scrollZoom: false,
                        toImageButtonOptions: {
                            format: "png",
                            filename: "marketnova_" + key,
                            scale: 2
                        }
                    }
                );

                count++;

            } catch (error) {

                console.warn(
                    "Chart rendering failed:",
                    key
                );
            }
        }

        if (!count) {
            message(container, "No compatible charts available.");
        }
    }

    function resize(container) {

        if (!container || !window.Plotly) return;

        container.querySelectorAll(".mn-chart-plot")
            .forEach(plot => {

                if (plot.offsetWidth > 0) {
                    Plotly.Plots.resize(plot);
                }

            });
    }

    return Object.freeze({
        render,
        clear,
        resize
    });

})();