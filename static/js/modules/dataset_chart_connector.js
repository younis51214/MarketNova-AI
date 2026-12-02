
/* MARKETNOVA AI - PLOTLY EVENT CONNECTOR */

"use strict";

(() => {

    let latestCharts = null;

    let revision = 0;

    let renderedRevision = -1;

    let rendering = false;

    function getContainer() {

        return document.getElementById(
            "visualizationGrid"
        );

    }

    function isVisible(container) {

        return Boolean(
            container &&
            container.getClientRects().length &&
            container.clientWidth > 0
        );

    }

    async function renderWhenVisible() {

        const container = getContainer();

        if (!isVisible(container)) return;

        if (!latestCharts || rendering) return;

        if (!window.MarketNovaCharts) {

            container.textContent =
                "Interactive chart engine unavailable.";

            return;

        }

        if (renderedRevision === revision) {

            window.MarketNovaCharts.resize(container);

            return;

        }

        rendering = true;

        const currentRevision = revision;

        try {

            await window.MarketNovaCharts.render(
                container,
                latestCharts
            );

            renderedRevision = currentRevision;

        } catch (error) {

            container.textContent =
                "Unable to render interactive charts.";

            console.error(
                "MarketNova chart rendering failed."
            );

        } finally {

            rendering = false;

            if (currentRevision !== revision) {

                requestAnimationFrame(
                    renderWhenVisible
                );

            }

        }

    }

    // Receive charts from the existing analyzer.

    document.addEventListener(
        "marketnova:charts-ready",
        event => {

            const charts = event.detail?.charts;

            latestCharts =
                charts && typeof charts === "object"
                    ? charts
                    : {};

            revision++;

            requestAnimationFrame(
                renderWhenVisible
            );

        }
    );

    // Render only when the chart panel is visible.

    document.addEventListener(
        "marketnova:tabchange",
        () => {

            requestAnimationFrame(
                renderWhenVisible
            );

        }
    );

    // Resize charts when their container changes.

    function initializeResize() {

        const container = getContainer();

        if (!container || !window.ResizeObserver) {

            return;

        }

        let previousWidth = 0;

        const observer = new ResizeObserver(() => {

            const width = container.clientWidth;

            if (width === previousWidth) return;

            previousWidth = width;

            if (width > 0) {

                requestAnimationFrame(
                    renderWhenVisible
                );

            }

        });

        observer.observe(container);

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initializeResize,
            { once: true }
        );

    } else {

        initializeResize();

    }

})();
