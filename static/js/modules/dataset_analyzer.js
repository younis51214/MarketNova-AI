
"use strict";

/* ==========================================
   MARKETNOVA AI - DATASET ANALYZER
   Intelligence Beyond Data
========================================== */

(function () {

    const API = "/api/datasets";

    const MAX_FILE_SIZE = 15 * 1024 * 1024;

    const ALLOWED_EXTENSIONS = [
        "csv",
        "xlsx",
        "json"
    ];

    const state = {
        selectedFile: null,
        activeDataset: null,
        report: null,
        busy: false,
        storage: null
    };

    const $ = (id) =>
        document.getElementById(id);


    // ======================================
    // SAFE HTML ELEMENT CREATION
    // ======================================

    function element(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined && text !== null) {
            node.textContent = String(text);
        }

        if (className) {
            node.className = className;
        }

        return node;

    }


    // ======================================
    // NUMBER FORMATTING
    // ======================================

    function formatNumber(value) {

        if (value === null ||
            value === undefined) {

            return "—";

        }

        if (typeof value !== "number") {
            return String(value);
        }

        return new Intl.NumberFormat("en-US", {
            maximumFractionDigits: 4
        }).format(value);

    }


    function setText(id, value) {

        const node = $(id);

        if (node) {
            node.textContent = formatNumber(value);
        }

    }


    function formatSize(bytes) {

        if (bytes < 1024) {
            return bytes + " B";
        }

        if (bytes < 1024 * 1024) {

            return (
                bytes / 1024
            ).toFixed(2) + " KB";

        }

        return (
            bytes / (1024 * 1024)
        ).toFixed(2) + " MB";

    }


    // ======================================
    // GLOBAL NOTIFICATIONS
    // ======================================

    function showMessage(message, type = "success") {

        const box = $("globalMessage");

        box.className = "global-message " + type;

        box.textContent = message;

        box.hidden = false;

    }


    function clearMessage() {

        $("globalMessage").hidden = true;

    }


    // ======================================
    // CSRF SECURITY TOKEN
    // ======================================

    function getCSRFToken() {

        const meta = document.querySelector(
            'meta[name="csrf-token"]'
        );

        return meta ? meta.content : "";

    }


    // ======================================
    // SECURE API REQUESTS
    // ======================================

    async function request(url, options = {}) {

        const headers = new Headers(
            options.headers || {}
        );

        headers.set(
            "Accept",
            "application/json"
        );

        const method = (
            options.method || "GET"
        ).toUpperCase();

        if (method !== "GET" && method !== "HEAD") {

            const csrfToken = getCSRFToken();

            if (!csrfToken) {

                throw new Error(
                    "Security token missing. Refresh the page."
                );

            }

            headers.set(
                "X-CSRFToken",
                csrfToken
            );

        }

        const response = await fetch(url, {

            ...options,

            headers,

            credentials: "same-origin",

            cache: "no-store"

        });

        const contentType =
            response.headers.get("content-type") || "";

        if (response.status === 401 ||
            response.redirected) {

            throw new Error(
                "Your session may have expired. Please log in again."
            );

        }

        if (!contentType.includes("application/json")) {

            throw new Error(
                "The server returned an unexpected response."
            );

        }

        const data = await response.json();

        if (
            response.status === 429 &&
            data.error === "USAGE_LIMIT_EXCEEDED"
        ) {

            renderUsageInformation(data.usage);

            throw new Error(
                "Daily analysis limit reached. " +
                "Visit Usage & Limits or upgrade your plan."
            );

        }

        if (
            response.status === 503 &&
            data.error === "USAGE_SERVICE_UNAVAILABLE"
        ) {

            throw new Error(
                "Usage verification is temporarily unavailable. " +
                "Please try again later."
            );

        }

        if (!response.ok || data.success === false) {

            throw new Error(

                typeof data.message === "string"
                    ? data.message
                    : "Unable to complete the request."

            );

        }

        return data;

    }


    // ======================================
    // LOADING STATE
    // ======================================

    function setLoading(active, message = "") {

        state.busy = active;

        $("analysisLoading").hidden = !active;

        $("uploadButton").disabled =
            active ||
            !state.selectedFile ||
            !canUploadDataset();

        $("refreshAnalysisButton").disabled = active;

        $("cleanDatasetButton").disabled = active;

        $("removeSelectedFile").disabled = active;

        $("datasetFile").disabled = active;

        $("newDatasetButton").disabled = active;

        if (active) {

            setText(
                "loadingMessage",
                message || "Processing your dataset..."
            );

        }

    }


    // ======================================
    // FILE VALIDATION
    // ======================================



    // MARKETNOVA_DYNAMIC_FRONTEND_STORAGE_V1

    function canUploadDataset() {

        return Boolean(
            state.storage &&
            state.storage.upload_available === true
        );

    }

    function validateStorageAllowance(file) {

        const storage = state.storage;

        if (!storage) {

            throw new Error(
                "Storage information is unavailable. " +
                "Refresh dataset history and try again."
            );

        }

        if (storage.dataset_limit_reached) {

            throw new Error(
                "Dataset limit reached. Upgrade your plan."
            );

        }

        if (!canUploadDataset()) {

            throw new Error(
                "Your subscription storage is full."
            );

        }

        const maximumBytes =
            storage.maximum_file_size_mb * 1024 * 1024;

        if (file.size > maximumBytes) {

            throw new Error(
                "Your plan allows files up to " +
                storage.maximum_file_size_mb +
                " MB."
            );

        }

        if (file.size > storage.remaining_bytes) {

            throw new Error(
                "Not enough storage available. " +
                "Select a smaller file or upgrade your plan."
            );

        }

    }

    function validateFile(file) {

        if (!file) {

            throw new Error(
                "Please select a dataset."
            );

        }

        const extension = file.name
            .split(".")
            .pop()
            .toLowerCase();

        if (!ALLOWED_EXTENSIONS.includes(extension)) {

            throw new Error(
                "Only CSV, XLSX and JSON files are supported."
            );

        }

        if (file.size === 0) {

            throw new Error(
                "The selected file is empty."
            );

        }

        if (file.size > MAX_FILE_SIZE) {

            throw new Error(
                "File exceeds the platform size limit."
            );

        }

        validateStorageAllowance(file);

    }


    // ======================================
    // SELECT DATASET
    // ======================================

    function selectFile(file) {

        if (state.busy) {
            return;
        }

        clearMessage();

        try {

            validateFile(file);

            state.selectedFile = file;

            setText(
                "selectedFileName",
                file.name
            );

            setText(
                "selectedFileSize",
                formatSize(file.size)
            );

            $("selectedFileCard").hidden = false;

            $("uploadButton").disabled =
                !canUploadDataset();

            if (!$("datasetName").value.trim()) {

                $("datasetName").value = file.name
                    .replace(/\.[^.]+$/, "")
                    .replace(/[_-]/g, " ")
                    .slice(0, 150);

            }

        } catch (error) {

            removeFile();

            showMessage(
                error.message,
                "error"
            );

        }

    }


    function removeFile() {

        state.selectedFile = null;

        $("datasetFile").value = "";

        $("selectedFileCard").hidden = true;

        $("uploadButton").disabled = true;

    }


    // ======================================
    // DRAG AND DROP SYSTEM
    // ======================================

    function initializeUpload() {

        const dropZone = $("dropZone");

        $("datasetFile").addEventListener(
            "change",
            function () {

                if (this.files.length) {
                    selectFile(this.files[0]);
                }

            }
        );

        ["dragenter", "dragover"].forEach(eventName => {

            dropZone.addEventListener(eventName, event => {

                event.preventDefault();

                if (!state.busy) {

                    dropZone.classList.add(
                        "drag-over"
                    );

                }

            });

        });

        ["dragleave", "drop"].forEach(eventName => {

            dropZone.addEventListener(eventName, event => {

                event.preventDefault();

                dropZone.classList.remove(
                    "drag-over"
                );

            });

        });

        dropZone.addEventListener("drop", event => {

            if (state.busy) {
                return;
            }

            const files = event.dataTransfer.files;

            if (files.length !== 1) {

                showMessage(
                    "Please select one dataset at a time.",
                    "error"
                );

                return;

            }

            selectFile(files[0]);

        });

        $("removeSelectedFile").addEventListener(
            "click",
            removeFile
        );

        $("newDatasetButton").addEventListener(
            "click",
            () => {

                $("uploadSection").scrollIntoView({
                    behavior: "smooth"
                });

                $("datasetFile").click();

            }
        );

        $("datasetUploadForm").addEventListener(
            "submit",
            uploadDataset
        );

    }


    // ======================================
    // UPLOAD AND ANALYZE DATASET
    // ======================================

    async function uploadDataset(event) {

        event.preventDefault();

        if (state.busy) {
            return;
        }

        clearMessage();

        try {

            validateFile(state.selectedFile);

            const formData = new FormData();

            formData.append(
                "dataset",
                state.selectedFile
            );

            formData.append(
                "dataset_name",
                $("datasetName").value.trim()
            );

            formData.append(
                "description",
                $("datasetDescription").value.trim()
            );

            setLoading(
                true,
                "Uploading your dataset..."
            );

            const result = await request(
                API + "/upload",
                {
                    method: "POST",
                    body: formData
                }
            );

            if (!result.dataset ||
                !result.dataset.public_id) {

                throw new Error(
                    "Dataset identifier was not returned."
                );

            }

            removeFile();

            $("datasetUploadForm").reset();

            setText(
                "loadingMessage",
                "Generating statistical analysis and insights..."
            );

            try {

                await loadAnalysis(
                    result.dataset.public_id
                );

                await loadHistory();

                showMessage(
                    "Dataset uploaded and analyzed successfully."
                );

            } catch (analysisError) {

                await loadHistory();

                showMessage(
                    "Dataset uploaded successfully. " +
                    "Analysis not completed: " +
                    analysisError.message,
                    "warning"
                );

            }

        } catch (error) {

            showMessage(
                error.message,
                "error"
            );

        } finally {

            setLoading(false);

        }

    }


    // ======================================
    // ANALYSIS REQUEST
    // ======================================



    // MARKETNOVA_SECURE_USAGE_V1

    function renderUsageInformation(usage) {

        if (!usage || typeof usage !== "object") {
            return;
        }

        if (usage.unlimited === true) {

            let panel = $("marketnovaUsagePanel");

            if (!panel) {

                panel = element(
                    "section",
                    null,
                    "insight-card"
                );

                panel.id = "marketnovaUsagePanel";

                $("globalMessage").insertAdjacentElement(
                    "afterend",
                    panel
                );

            }

            panel.replaceChildren(

                element(
                    "h3",
                    "Owner Access - Unlimited Analyses"
                ),

                element(
                    "p",
                    formatNumber(usage.used) +
                    " recorded analyses. No daily quota."
                )

            );

            return;

        }

        const used = Number(usage.used);
        const limit = Number(usage.limit);
        const remaining = Number(usage.remaining);

        if (
            !Number.isFinite(used) ||
            !Number.isFinite(limit) ||
            !Number.isFinite(remaining) ||
            used < 0 ||
            limit < 0 ||
            remaining < 0
        ) {
            return;
        }

        let panel = $("marketnovaUsagePanel");

        if (!panel) {

            panel = element(
                "section",
                null,
                "insight-card"
            );

            panel.id = "marketnovaUsagePanel";

            panel.setAttribute(
                "aria-live",
                "polite"
            );

            const message = $("globalMessage");

            if (!message) {
                return;
            }

            message.insertAdjacentElement(
                "afterend",
                panel
            );

        }

        panel.replaceChildren();

        const exhausted = remaining <= 0;

        panel.appendChild(

            element(
                "h3",
                "Daily Analysis Allowance"
            )

        );

        panel.appendChild(

            element(
                "p",
                formatNumber(used) +
                " / " +
                formatNumber(limit) +
                " analyses used"
            )

        );

        const progress = element("progress");

        progress.max = Math.max(1, limit);

        progress.value = Math.min(
            used,
            progress.max
        );

        progress.style.width = "100%";

        progress.setAttribute(
            "aria-label",
            "Daily analysis usage"
        );

        panel.appendChild(progress);

        panel.appendChild(

            element(
                "p",
                formatNumber(remaining) +
                " analyses remaining today."
            )

        );

        if (typeof usage.reset_at === "string") {

            const resetDate = new Date(
                usage.reset_at
            );

            if (!Number.isNaN(resetDate.getTime())) {

                panel.appendChild(

                    element(
                        "p",
                        "Next reset: " +
                        resetDate.toLocaleString()
                    )

                );

            }

        }

        if (exhausted) {

            panel.appendChild(

                element(
                    "p",
                    "Daily limit reached. Upgrade your plan " +
                    "or wait for the next reset."
                )

            );

        }

        const links = element("div");

        links.style.display = "flex";
        links.style.gap = "16px";
        links.style.flexWrap = "wrap";

        const usageLink = element(
            "a",
            "View Usage & Limits"
        );

        usageLink.href = "/usage-limits";

        links.appendChild(usageLink);

        const upgradeLink = element(
            "a",
            "View Subscription Plans"
        );

        upgradeLink.href = "/pricing";

        links.appendChild(upgradeLink);

        panel.appendChild(links);

    }

    async function loadAnalysis(publicId) {

        const result = await request(

            API + "/" +
            encodeURIComponent(publicId) +
            "/analysis",

            {
                method: "POST"
            }

        );

        renderUsageInformation(result.usage);

        state.activeDataset = result.dataset;

        state.report = result;

        renderAnalysis(result);

    }


    // ======================================
    // TABLE RENDERING
    // ======================================

    function renderTable(id, columns, rows) {

        const table = $(id);

        const head = table.querySelector("thead");

        const body = table.querySelector("tbody");

        head.replaceChildren();

        body.replaceChildren();

        const headerRow = element("tr");

        columns.forEach(column => {

            headerRow.appendChild(
                element("th", column)
            );

        });

        head.appendChild(headerRow);

        if (!rows.length) {

            const row = element("tr");

            const cell = element(
                "td",
                "No data available.",
                "empty-state"
            );

            cell.colSpan = Math.max(
                columns.length,
                1
            );

            row.appendChild(cell);

            body.appendChild(row);

            return;

        }

        rows.forEach(values => {

            const row = element("tr");

            values.forEach(value => {

                row.appendChild(

                    element(
                        "td",
                        formatNumber(value)
                    )

                );

            });

            body.appendChild(row);

        });

    }


    // ======================================
    // RENDER SUMMARY CARDS
    // ======================================

    function renderSummary(summary, insights) {

        setText("metricRows", summary.total_rows);

        setText(
            "metricColumns",
            summary.total_columns
        );

        setText(
            "metricQuality",
            summary.data_quality_score == null
                ? "—"
                : summary.data_quality_score + "%"
        );

        setText(
            "metricMissing",
            summary.missing_values
        );

        setText(
            "metricDuplicates",
            summary.duplicate_rows
        );

        setText(
            "metricInsights",
            insights.total_insights || 0
        );

    }


    // ======================================
    // DATASET PREVIEW
    // ======================================

    function renderPreview(summary) {

        const preview = summary.preview || {};

        const columns = preview.columns || [];

        const records = preview.records || [];

        renderTable(

            "datasetPreviewTable",

            columns,

            records.map(record =>

                columns.map(column => record[column])

            )

        );

        setText(

            "previewRowCount",

            "Showing " + records.length + " records"

        );

        const information =
            summary.column_information || [];

        renderTable(

            "columnInformationTable",

            [
                "Column",
                "Data Type",
                "Missing",
                "Unique Values"
            ],

            information.map(column => [

                column.name,

                column.data_type,

                column.missing_values,

                column.unique_values

            ])

        );

    }


    // ======================================
    // REUSABLE INFORMATION CARD
    // ======================================

    function appendInfo(container, title, message) {

        const card = element(
            "article",
            null,
            "insight-card"
        );

        card.appendChild(
            element("h3", title)
        );

        card.appendChild(
            element("p", message)
        );

        container.appendChild(card);

    }


    // ======================================
    // EXPLORATORY DATA ANALYSIS
    // ======================================

    function renderEDA(eda) {

        const numeric = eda.numeric_analysis || {};

        renderTable(

            "edaStatisticsTable",

            [
                "Column",
                "Mean",
                "Median",
                "Mode",
                "Std. Dev.",
                "Minimum",
                "Maximum"
            ],

            Object.entries(numeric).map(
                ([column, values]) => [

                    column,

                    values.mean,

                    values.median,

                    values.mode,

                    values.std,

                    values.min,

                    values.max

                ]
            )

        );

        const summary = $("edaSummary");

        summary.replaceChildren();

        appendInfo(

            summary,

            "Numerical Analysis",

            Object.keys(numeric).length +
            " numerical columns analyzed."

        );

        const missing = $("missingValueAnalysis");

        missing.replaceChildren();

        const missingValues =
            eda.missing_value_analysis || {};

        Object.entries(missingValues).forEach(
            ([column, details]) => {

                appendInfo(

                    missing,

                    column,

                    JSON.stringify(details)

                );

            }
        );

        if (!missing.children.length) {

            appendInfo(
                missing,
                "Missing Values",
                "No missing values reported."
            );

        }

        const outliers = $("outlierAnalysis");

        outliers.replaceChildren();

        Object.entries(
            eda.outlier_analysis || {}
        ).forEach(([column, details]) => {

            appendInfo(

                outliers,

                column,

                JSON.stringify(details)

            );

        });

        if (!outliers.children.length) {

            appendInfo(
                outliers,
                "Outlier Analysis",
                "No outlier results reported."
            );

        }

    }


    // ======================================
    // ADVANCED STATISTICS
    // ======================================

    function renderStatistics(statistics) {

        const distribution = $("statisticalResults");

        const confidence = $("confidenceIntervalResults");

        const normality = $("normalityResults");

        distribution.replaceChildren();

        confidence.replaceChildren();

        normality.replaceChildren();

        const columns =
            statistics.column_analysis || {};

        Object.entries(columns).forEach(
            ([column, result]) => {

                const dist = result.distribution || {};

                const interval =
                    result.confidence_interval || {};

                const test = result.normality || {};

                appendInfo(

                    distribution,

                    column,

                    dist.distribution ||
                    dist.status ||
                    "Unavailable"

                );

                appendInfo(

                    confidence,

                    column,

                    interval.status === "completed"

                        ? "95% confidence interval: " +

                          formatNumber(interval.lower_bound) +

                          " to " +

                          formatNumber(interval.upper_bound)

                        : "Insufficient usable data."

                );

                appendInfo(

                    normality,

                    column,

                    test.conclusion ||
                    test.status ||
                    "Unavailable"

                );

            }
        );

    }


    // ======================================
    // BUSINESS INTELLIGENCE
    // ======================================

    function renderInsights(report) {

        const metrics = $("businessMetrics");

        const insights = $("businessInsightsList");

        const campaigns = $("campaignRankings");

        metrics.replaceChildren();

        insights.replaceChildren();

        campaigns.replaceChildren();

        const revenue = report.revenue_metrics || {};

        const profit = report.profitability_metrics || {};

        const campaign = report.campaign_metrics || {};

        const cards = [

            ["Recorded Revenue", revenue.total_revenue],

            ["Recorded Cost", profit.total_cost],

            ["Estimated Profit", profit.estimated_profit],

            [
                "Estimated Profit Margin",
                profit.estimated_profit_margin,
                "%"
            ],

            [
                "Return on Recorded Cost",
                profit.return_on_recorded_cost,
                "%"
            ],

            ["Marketing Channels", campaign.campaign_count]

        ];

        cards.forEach(([label, value, suffix]) => {

            if (value === undefined || value === null) {
                return;
            }

            const card = element(
                "article",
                null,
                "metric-card"
            );

            card.appendChild(
                element("span", label)
            );

            card.appendChild(

                element(

                    "strong",

                    formatNumber(value) + (suffix || "")

                )

            );

            metrics.appendChild(card);

        });

        (report.insights || []).forEach(item => {

            const priority = [

                "high",
                "medium",
                "low"

            ].includes(item.priority)

                ? item.priority

                : "medium";

            const card = element(

                "article",

                null,

                "insight-card " + priority

            );

            card.appendChild(

                element(

                    "span",

                    item.category,

                    "insight-category"

                )

            );

            card.appendChild(
                element("h3", item.title)
            );

            card.appendChild(
                element("p", item.message)
            );

            insights.appendChild(card);

        });

        (campaign.campaign_rankings || []).forEach(
            item => {

                appendInfo(

                    campaigns,

                    item.campaign,

                    "Recorded revenue: " +

                    formatNumber(item.revenue)

                );

            }
        );

    }


    // ======================================
    // VISUALIZATION PREPARATION
    // ======================================

    function prepareVisualizations(report) {

        const grid = $("visualizationGrid");

        grid.replaceChildren();

        const charts = report.charts || {};

        Object.entries(charts).forEach(
            ([name, specification]) => {

                const card = element(
                    "article",
                    null,
                    "chart-card"
                );

                const title = name.replace(
                    /_/g,
                    " "
                );

                card.appendChild(
                    element("h3", title)
                );

                const container = element(

                    "div",

                    "Chart rendering pending.",

                    "chart-container"

                );

                container.dataset.chart = name;

                card.appendChild(container);

                grid.appendChild(card);

            }
        );

        document.dispatchEvent(

            new CustomEvent(

                "marketnova:charts-ready",

                {
                    detail: { charts }
                }

            )

        );

    }


    // ======================================
    // COMPLETE ANALYSIS RENDERING
    // ======================================

    function renderAnalysis(result) {

        const summary = result.summary || {};

        const insights = result.insights || {};

        const dataset = result.dataset || {};

        $("analysisWorkspace").hidden = false;

        $("cleaningResults").hidden = true;

        setText(

            "activeDatasetName",

            dataset.dataset_name || "Dataset"

        );

        setText(

            "activeDatasetDetails",

            formatNumber(summary.total_rows) +

            " records · " +

            formatNumber(summary.total_columns) +

            " columns"

        );

        renderSummary(summary, insights);

        renderPreview(summary);

        renderEDA(result.eda || {});

        renderStatistics(result.statistics || {});

        renderInsights(insights);

        prepareVisualizations(
            result.visualizations || {}
        );

        activateTab("overview");

        $("analysisWorkspace").scrollIntoView({

            behavior: "smooth",

            block: "start"

        });

    }


    // ======================================
    // ANALYSIS TAB NAVIGATION
    // ======================================

    function activateTab(name) {

        if (name === "history") {

            $("tab-history").scrollIntoView({
                behavior: "smooth"
            });

            return;

        }

        if (!state.activeDataset) {

            showMessage(

                "Upload or open a dataset first.",

                "warning"

            );

            return;

        }

        const target = $("tab-" + name);

        if (!target) {
            return;
        }

        document.querySelectorAll(

            "#analysisWorkspace .tab-panel"

        ).forEach(panel => {

            panel.hidden = panel !== target;

        });

        document.querySelectorAll(

            ".tab-button"

        ).forEach(button => {

            const active =
                button.dataset.tab === name;

            button.classList.toggle(
                "active",
                active
            );

            button.setAttribute(
                "aria-pressed",
                String(active)
            );

        });

        document.dispatchEvent(

            new CustomEvent(

                "marketnova:tabchange",

                {
                    detail: { tab: name }
                }

            )

        );

    }


    // ======================================
    // DATA CLEANING REQUEST
    // ======================================

    async function cleanDataset(event) {

        event.preventDefault();

        if (state.busy || !state.activeDataset) {
            return;
        }

        clearMessage();

        const options = {};

        const form = $("cleaningForm");

        form.querySelectorAll(

            'input[type="checkbox"]'

        ).forEach(input => {

            options[input.name] = input.checked;

        });

        form.querySelectorAll("select").forEach(
            select => {

                options[select.name] = select.value;

            }
        );

        try {

            setLoading(
                true,
                "Cleaning your dataset..."
            );

            const result = await request(

                API + "/" +

                encodeURIComponent(
                    state.activeDataset.public_id
                ) +

                "/clean",

                {

                    method: "POST",

                    headers: {

                        "Content-Type":
                            "application/json"

                    },

                    body: JSON.stringify(options)

                }

            );

            renderCleaningResults(
                result.report || {}
            );

            showMessage(

                "Cleaning completed. Original dataset preserved."

            );

        } catch (error) {

            showMessage(
                error.message,
                "error"
            );

        } finally {

            setLoading(false);

        }

    }


    // ======================================
    // CLEANING RESULTS
    // ======================================

    function renderCleaningResults(report) {

        $("cleaningResults").hidden = false;

        const comparison = $("cleaningComparison");

        const operations = $("cleaningOperations");

        comparison.replaceChildren();

        operations.replaceChildren();

        const before = report.before || {};

        const after = report.after || {};

        appendInfo(

            comparison,

            "Data Quality Before Cleaning",

            formatNumber(before.data_quality_score) + "%"

        );

        appendInfo(

            comparison,

            "Data Quality After Cleaning",

            formatNumber(after.data_quality_score) + "%"

        );

        appendInfo(

            comparison,

            "Rows Removed",

            formatNumber(report.rows_removed)

        );

        appendInfo(

            comparison,

            "Columns Removed",

            formatNumber(report.columns_removed)

        );

        Object.entries(

            report.operations || {}

        ).forEach(([name, details]) => {

            appendInfo(

                operations,

                name.replace(/_/g, " "),

                JSON.stringify(details)

            );

        });

    }


    // ======================================
    // DATASET HISTORY
    // ======================================

    async function loadHistory() {

        try {

            const result = await request(API);

            const body = $("datasetHistoryBody");

            body.replaceChildren();

            const datasets = result.datasets || [];

            if (!datasets.length) {

                const row = element("tr");

                const cell = element(

                    "td",

                    "No datasets uploaded yet.",

                    "empty-state"

                );

                cell.colSpan = 7;

                row.appendChild(cell);

                body.appendChild(row);

            }

            datasets.forEach(dataset => {

                const row = element("tr");

                const values = [

                    dataset.dataset_name,

                    String(
                        dataset.file_extension || ""
                    ).toUpperCase(),

                    formatSize(dataset.file_size || 0),

                    dataset.row_count,

                    dataset.status,

                    dataset.created_at || "—"

                ];

                values.forEach(value => {

                    row.appendChild(

                        element(
                            "td",
                            formatNumber(value)
                        )

                    );

                });

                const actions = element(
                    "td",
                    null,
                    "table-actions"
                );

                const openButton = element(
                    "button",
                    "Analyze"
                );

                openButton.title =
                    "Run analysis using one daily analysis allowance";

                openButton.type = "button";

                openButton.addEventListener(
                    "click",
                    () => openDataset(dataset.public_id)
                );

                actions.appendChild(openButton);

                row.appendChild(actions);

                body.appendChild(row);

            });

            renderStorage(
                result.storage || {}
            );

        } catch (error) {

            state.storage = null;

            $("uploadButton").disabled = true;

            const panel = $("marketnovaStoragePanel");

            if (panel) {

                panel.replaceChildren(

                    element(
                        "p",
                        "Storage information unavailable. " +
                        "Refresh dataset history."
                    )

                );

            }

            showMessage(
                error.message,
                "warning"
            );

        }

    }


    // ======================================
    // STORAGE MANAGEMENT
    // ======================================



    function renderStorage(storage) {

        const valid = [

            storage.maximum_bytes,
            storage.remaining_bytes,
            storage.maximum_file_size_mb,
            storage.dataset_count,
            storage.maximum_datasets,
            storage.remaining_datasets

        ].every(value =>

            Number.isSafeInteger(value) && value >= 0

        );

        if (
            !valid ||
            storage.maximum_bytes <= 0 ||
            storage.maximum_file_size_mb <= 0 ||
            typeof storage.upload_available !== "boolean"
        ) {

            state.storage = null;

            $("uploadButton").disabled = true;

            throw new Error(
                "Storage limits could not be verified."
            );

        }

        state.storage = storage;

        const raw = Number(
            storage.usage_percentage || 0
        );

        const percentage = Number.isFinite(raw)

            ? Math.max(0, raw)

            : 0;

        setText(
            "storagePercentage",
            percentage.toFixed(1) + "%"
        );

        $("storageProgress").style.width =
            Math.min(100, percentage) + "%";

        setText(

            "storageDescription",

            formatNumber(storage.used_mb) +

            " / " +

            formatNumber(storage.maximum_mb) +

            " MB used"

        );

        let panel = $("marketnovaStoragePanel");

        if (!panel) {

            panel = element(
                "section",
                null,
                "insight-card"
            );

            panel.id = "marketnovaStoragePanel";

            panel.setAttribute(
                "aria-live",
                "polite"
            );

            $("uploadSection").prepend(panel);

        }

        panel.replaceChildren();

        const plan = String(
            storage.plan || "Unknown"
        );

        panel.appendChild(

            element(
                "h3",
                plan.charAt(0).toUpperCase() +
                plan.slice(1) +
                " Plan - Dataset Storage"
            )

        );

        panel.appendChild(

            element(
                "p",
                "Datasets: " +
                storage.dataset_count +
                " / " +
                storage.maximum_datasets
            )

        );

        panel.appendChild(

            element(
                "p",
                "Available dataset slots: " +
                storage.remaining_datasets
            )

        );

        panel.appendChild(

            element(
                "p",
                "Maximum file size: " +
                storage.maximum_file_size_mb +
                " MB"
            )

        );

        panel.appendChild(

            element(
                "p",
                "Remaining storage: " +
                formatNumber(storage.remaining_mb) +
                " MB"
            )

        );

        const available = canUploadDataset();

        panel.appendChild(

            element(
                "p",

                available

                    ? "Dataset uploads available."

                    : "Upload limit reached. Upgrade your plan."

            )

        );

        const link = element(
            "a",
            "View Subscription Plans"
        );

        link.href = "/pricing";

        panel.appendChild(link);

        $("uploadButton").disabled =

            state.busy ||
            !state.selectedFile ||
            !available;

        if (state.selectedFile) {

            try {

                validateStorageAllowance(
                    state.selectedFile
                );

            } catch (error) {

                removeFile();

                showMessage(
                    error.message,
                    "warning"
                );

            }

        }

    }




    // ======================================
    // OPEN EXISTING DATASET
    // ======================================

    async function openDataset(publicId) {

        if (state.busy) {
            return;
        }

        clearMessage();

        try {

            setLoading(
                true,
                "Loading dataset analysis..."
            );

            await loadAnalysis(publicId);

        } catch (error) {

            showMessage(
                error.message,
                "error"
            );

        } finally {

            setLoading(false);

        }

    }


    // ======================================
    // INITIALIZE APPLICATION
    // ======================================

    function initialize() {

        $("uploadButton").disabled = true;

        initializeUpload();

        document.querySelectorAll(

            "[data-tab]"

        ).forEach(button => {

            button.addEventListener(
                "click",
                () => activateTab(button.dataset.tab)
            );

        });

        $("cleaningForm").addEventListener(

            "submit",

            cleanDataset

        );

        $("refreshHistoryButton").addEventListener(

            "click",

            loadHistory

        );

        $("refreshAnalysisButton").addEventListener(

            "click",

            () => {

                if (state.activeDataset) {

                    openDataset(
                        state.activeDataset.public_id
                    );

                }

            }

        );

        loadHistory();

    }


    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initialize,

            { once: true }

        );

    } else {

        initialize();

    }

})();
