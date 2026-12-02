"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const features = {

        "/marketing-analytics": "analytics",

        "/marketing-advisor": "ai-assistant",

        "/business-health": "health-score",

        "/revenue-leakage": "revenue-leakage",

        "/business-reports": "reports",

        "/growth-roadmap": "roadmap",

        "/marketing-automation": "automation"
    };

    const feature = features[location.pathname];

    if (!feature) return;

    const fields = [
        "revenue",
        "marketing_spend",
        "impressions",
        "clicks",
        "conversions",
        "customers"
    ];

    const form = Array.from(
        document.querySelectorAll("form")
    ).find(form => fields.every(
        key => form.querySelector(
            `input[name="${key}"]`
        )
    ));

    if (!form) {

        console.warn(
            "MarketNova: Compatible metrics form not found."
        );

        return;
    }

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    )?.content;

    function create(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) {
            node.textContent = text;
        }

        if (className) {
            node.className = className;
        }

        return node;
    }

    const panel = create(
        "section",
        undefined,
        "mn-connector"
    );

    panel.append(

        create(
            "h2",
            "Connect Your Dataset"
        ),

        create(
            "p",
            "Import marketing metrics from your uploaded datasets."
        )
    );

    const select = create("select");

    select.setAttribute(
        "aria-label",
        "Select dataset"
    );

    const placeholder = create(
        "option",
        "Select a dataset"
    );

    placeholder.value = "";

    select.append(placeholder);

    const inspect = create(
        "button",
        "Inspect Dataset"
    );

    inspect.type = "button";

    inspect.disabled = true;

    const controls = create(
        "div",
        undefined,
        "mn-connector-controls"
    );

    controls.append(select, inspect);

    const status = create("p");

    status.setAttribute("role", "status");

    status.setAttribute("aria-live", "polite");

    const preview = create("div");

    const confirmLabel = create(
        "label",
        undefined,
        "mn-connector-confirm"
    );

    const confirm = create("input");

    confirm.type = "checkbox";

    confirmLabel.append(

        confirm,

        create(
            "span",
            "I have reviewed the mapping, currency, reporting period and dataset totals."
        )
    );

    confirmLabel.hidden = true;

    const importButton = create(
        "button",
        "Import Dataset Metrics"
    );

    importButton.type = "button";

    importButton.disabled = true;

    const uploadLink = create(
        "a",
        "Upload a new dataset"
    );

    uploadLink.href = "/dataset-analyzer";

    panel.append(

        controls,

        uploadLink,

        status,

        preview,

        confirmLabel,

        importButton
    );

    form.before(panel);

    let result = null;

    let busy = false;

    function reset() {

        result = null;

        preview.replaceChildren();

        confirm.checked = false;

        confirmLabel.hidden = true;

        importButton.disabled = true;
    }

    function setBusy(value) {

        busy = value;

        select.disabled = value;

        inspect.disabled = (
            value || !select.value
        );

        importButton.disabled = (
            value
            || !result?.import_allowed
            || !confirm.checked
        );
    }

    select.addEventListener("change", () => {

        reset();

        status.textContent = "";

        inspect.disabled = !select.value;
    });

    confirm.addEventListener("change", () => {

        importButton.disabled = (
            busy
            || !result?.import_allowed
            || !confirm.checked
        );
    });

    async function loadDatasets() {

        setBusy(true);

        status.textContent = "Loading datasets...";

        try {

            const response = await fetch(
                "/api/datasets",
                {
                    credentials: "same-origin",
                    cache: "no-store"
                }
            );

            if (
                !response.ok
                || response.redirected
            ) {

                throw new Error(
                    "Unable to load datasets."
                );
            }

            const data = await response.json();

            const datasets = data.datasets;

            if (!Array.isArray(datasets)) {

                throw new Error(
                    "Invalid dataset response."
                );
            }

            datasets.forEach(dataset => {

                if (
                    typeof dataset.public_id
                    !== "string"
                ) return;

                const option = create(

                    "option",

                    dataset.dataset_name
                    || dataset.original_filename
                    || "Dataset"
                );

                option.value = dataset.public_id;

                select.append(option);
            });

            status.textContent = datasets.length

                ? "Select a dataset to continue."

                : "No datasets found. Upload a dataset first.";

        } catch (error) {

            status.textContent = error.message;

        } finally {

            setBusy(false);
        }
    }

    function render(data) {

        preview.replaceChildren();

        const compatibility =
            data.compatibility?.[feature];

        if (!compatibility) {

            throw new Error(
                "Compatibility result unavailable."
            );
        }

        preview.append(

            create(
                "h3",
                "Dataset Mapping Preview"
            ),

            create(
                "p",
                `Coverage: ${compatibility.coverage}%`
            )
        );

        const grid = create(
            "div",
            undefined,
            "mn-connector-grid"
        );

        fields.forEach(key => {

            const card = create(
                "article",
                undefined,
                "mn-connector-metric"
            );

            const value = data.metrics?.[key];

            card.append(

                create(
                    "span",
                    key.replaceAll("_", " ")
                ),

                create(
                    "strong",

                    Number.isFinite(value)

                        ? value.toLocaleString(
                            "en-US",
                            {
                                maximumFractionDigits: 4
                            }
                        )

                        : "Unavailable"
                ),

                create(
                    "small",

                    data.mapping?.[key]

                        || "No mapped column"
                )
            );

            grid.append(card);
        });

        preview.append(grid);

        const messages = [

            ...(data.warnings || []),

            ...(data.limitations || [])
        ];

        if (
            compatibility.missing_metrics?.length
        ) {

            messages.unshift(

                "Missing required metrics: "

                + compatibility.missing_metrics.join(", ")
            );
        }

        if (
            Object.keys(data.ambiguous || {}).length
        ) {

            messages.unshift(

                "Ambiguous columns detected. Review the dataset before importing."
            );
        }

        const list = create("ul");

        messages.forEach(message => {

            list.append(
                create("li", message)
            );
        });

        preview.append(list);

        const allFieldsAvailable = fields.every(

            key => Number.isFinite(
                data.metrics?.[key]
            )
        );

        data.import_allowed = Boolean(

            data.import_allowed

            && allFieldsAvailable
        );

        result = data;

        confirmLabel.hidden = !data.import_allowed;

        status.textContent = data.import_allowed

            ? "Dataset ready. Confirm the values before importing."

            : "Dataset requires correction before automatic import.";
    }

    inspect.addEventListener("click", async () => {

        if (busy || !select.value) return;

        reset();

        setBusy(true);

        status.textContent = "Inspecting dataset...";

        try {

            if (!csrf) {

                throw new Error(
                    "Refresh the page to restore the security token."
                );
            }

            const response = await fetch(

                "/api/dataset-connector/inspect",

                {

                    method: "POST",

                    credentials: "same-origin",

                    cache: "no-store",

                    headers: {

                        "Content-Type": "application/json",

                        "X-CSRFToken": csrf
                    },

                    body: JSON.stringify({

                        dataset_id: select.value,

                        feature: feature
                    })
                }
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(

                    data.message

                    || "Dataset inspection failed."
                );
            }

            render(data);

        } catch (error) {

            reset();

            status.textContent = error.message;

        } finally {

            setBusy(false);
        }
    });

    importButton.addEventListener("click", () => {

        if (
            busy
            || !result?.import_allowed
            || !confirm.checked
        ) return;

        const targets = fields.map(key => ({

            input: form.querySelector(
                `input[name="${key}"]`
            ),

            value: result.metrics[key]
        }));

        if (targets.some(item => (

            !item.input

            || !Number.isFinite(item.value)

        ))) {

            status.textContent = (
                "Unable to import incomplete metrics."
            );

            return;
        }

        targets.forEach(({input, value}) => {

            input.value = String(value);

            input.dispatchEvent(
                new Event(
                    "input",
                    {bubbles: true}
                )
            );

            input.dispatchEvent(
                new Event(
                    "change",
                    {bubbles: true}
                )
            );
        });

        status.textContent = (
            "Metrics imported successfully. Review the form and generate your analysis."
        );

        form.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });
    });

    loadDatasets();

});