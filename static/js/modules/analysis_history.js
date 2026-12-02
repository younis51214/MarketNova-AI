"use strict";

(() => {

    const $ = id => document.getElementById(id);

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    )?.content;

    let page = 1;

    let busy = false;

    let hasNext = false;

    const perPage = 20;

    function element(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) {

            node.textContent = String(text);

        }

        if (className) {

            node.className = className;

        }

        return node;
    }

    function message(text, error = false) {

        $("historyMessage").textContent = text;

        $("historyMessage").className =

            error ? "history-error" : "";

    }

    async function api(url, options = {}) {

        const response = await fetch(url, {

            credentials: "same-origin",

            cache: "no-store",

            ...options

        });

        if (
            response.redirected ||
            response.status === 401
        ) {

            throw new Error(
                "Please log in again."
            );

        }

        if (!response.headers.get("content-type")
            ?.includes("application/json")) {

            throw new Error(
                "Unexpected server response."
            );

        }

        const data = await response.json();

        if (!response.ok || data.success === false) {

            throw new Error(
                data.message || "Request failed."
            );

        }

        return data;
    }

    function updateControls() {

        $("historyFilter").disabled = busy;

        $("refreshHistory").disabled = busy;

        $("previousPage").disabled =

            busy || page <= 1;

        $("nextPage").disabled =

            busy || !hasNext;

        document.querySelectorAll(
            ".history-actions button"
        ).forEach(button => {

            button.disabled = busy;

        });
    }

    function formatDate(value) {

        const date = new Date(value);

        return Number.isNaN(date.getTime())

            ? "Date unavailable"

            : date.toLocaleString();

    }

    function formatFeature(value) {

        return String(value)

            .replaceAll("-", " ")

            .replace(/\b\w/g, char =>

                char.toUpperCase()
            );
    }

    function renderStorage(storage) {

        $("historyCount").textContent =

            storage.record_count;

        $("historyStorage").textContent =

            (storage.used_bytes / 1048576).toFixed(2)

            + " / "

            + (storage.maximum_bytes / 1048576).toFixed(0)

            + " MB";

        $("historyRemaining").textContent =

            Math.max(

                0,

                storage.maximum_records -

                storage.record_count
            );
    }

    function renderRecords(records) {

        const container = $("historyList");

        container.replaceChildren();

        if (!records.length) {

            container.appendChild(

                element(

                    "div",

                    "No saved analyses found.",

                    "history-empty"
                )
            );

            return;
        }

        for (const record of records) {

            const row = element(
                "article", undefined, "history-record"
            );

            const information = element("div");

            information.append(

                element("h3", record.title),

                element(

                    "p",

                    formatFeature(record.feature)

                    + " | "

                    + formatDate(record.created_at)
                )
            );

            const actions = element(
                "div", undefined, "history-actions"
            );

            const view = element(
                "button", "View", "history-button"
            );

            const remove = element(

                "button",

                "Delete",

                "history-button history-delete"
            );

            view.type = "button";

            remove.type = "button";

            view.addEventListener("click", () => {

                viewRecord(record.public_id);

            });

            remove.addEventListener("click", () => {

                deleteRecord(record.public_id);

            });

            actions.append(view, remove);

            row.append(information, actions);

            container.appendChild(row);

        }
    }

    async function loadHistory() {

        if (busy) return;

        busy = true;

        updateControls();

        message("Loading saved analyses...");

        try {

            const params = new URLSearchParams({

                page: String(page),

                per_page: String(perPage)

            });

            if ($("historyFilter").value) {

                params.set(

                    "feature",

                    $("historyFilter").value
                );
            }

            const data = await api(

                "/api/analysis-history?"

                + params.toString()
            );

            if (!Array.isArray(data.records)) {

                throw new Error(
                    "Invalid history response."
                );

            }

            hasNext = data.has_next === true;

            renderStorage(data.storage);

            renderRecords(data.records);

            $("pageInformation").textContent =

                "Page " + page;

            message(

                data.total + " matching analyses"

            );

        } catch (error) {

            hasNext = false;

            $("historyList").replaceChildren();

            message(error.message, true);

        } finally {

            busy = false;

            updateControls();

        }
    }

    async function viewRecord(id) {

        if (busy) return;

        busy = true;

        updateControls();

        $("historyDetails").hidden = true;

        try {

            const data = await api(

                "/api/analysis-history/"

                + encodeURIComponent(id)
            );

            $("detailTitle").textContent =

                data.analysis.title;

            

            // MARKETNOVA_REPORT_VIEWER_V1

            if (window.MarketNovaReportViewer) {

                window.MarketNovaReportViewer.render(

                    $("detailContent"),

                    data.analysis,

                    data.result
                );

            } else {

                $("detailContent").replaceChildren(

                    element(

                        "pre",

                        JSON.stringify(data.result, null, 2),

                        "history-result"
                    )
                );
            }



            $("historyDetails").hidden = false;

            $("historyDetails").scrollIntoView({

                behavior: "smooth"

            });

        } catch (error) {

            message(error.message, true);

        } finally {

            busy = false;

            updateControls();

        }
    }

    async function deleteRecord(id) {

        if (busy) return;

        if (!csrf) {

            message(
                "Refresh your security token.", true
            );

            return;
        }

        if (!window.confirm(

            "Permanently delete this saved analysis?"

        )) return;

        busy = true;

        updateControls();

        let deleted = false;

        try {

            await api(

                "/api/analysis-history/"

                + encodeURIComponent(id),

                {

                    method: "DELETE",

                    headers: {

                        "X-CSRFToken": csrf

                    }
                }
            );

            deleted = true;

            $("historyDetails").hidden = true;

            $("detailContent").replaceChildren();

            page = 1;

        } catch (error) {

            message(error.message, true);

        } finally {

            busy = false;

            updateControls();

        }

        if (deleted) {

            await loadHistory();

        }
    }

    $("historyFilter").addEventListener("change", () => {

        page = 1;

        $("historyDetails").hidden = true;

        $("detailContent").replaceChildren();

        loadHistory();

    });

    $("refreshHistory").addEventListener(

        "click", loadHistory
    );

    $("previousPage").addEventListener("click", () => {

        if (busy || page <= 1) return;

        page--;

        loadHistory();

    });

    $("nextPage").addEventListener("click", () => {

        if (busy || !hasNext) return;

        page++;

        loadHistory();

    });

    $("closeDetails").addEventListener("click", () => {

        $("historyDetails").hidden = true;

        $("detailContent").replaceChildren();

    });

    loadHistory();

})();