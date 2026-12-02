/* MARKETNOVA AI
   SECURE SUBSCRIPTION MANAGEMENT */

"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const root = document.getElementById(
        "mnSubscriptionControls"
    );

    if (!root) return;

    const csrf = root.dataset.csrf || "";

    const currentPlan = root.dataset.plan || "free";

    const levels = {
        free: 0,
        starter: 1,
        growth: 2,
        scale: 3
    };

    const find = (id) => document.getElementById(id);

    const notice = find("mnSubscriptionNotice");

    const downgrade = find("mnDowngradePlan");

    const billing = find("mnRenewalBilling");

    let pendingChange = null;

    let busy = false;

    let loaded = false;

    function showMessage(message, status = "info") {

        notice.textContent = message;

        notice.dataset.status = status;

    }

    async function api(url, method = "GET", data = null) {

        const options = {
            method,
            credentials: "same-origin",
            cache: "no-store",
            headers: {
                "Accept": "application/json"
            }
        };

        if (method === "POST") {

            if (!csrf) {
                throw new Error(
                    "Security token unavailable. Refresh the page."
                );
            }

            options.headers["X-CSRFToken"] = csrf;

            options.headers["Content-Type"] =
                "application/json";

            options.body = JSON.stringify(data || {});

        }

        const response = await fetch(url, options);

        const type = response.headers.get(
            "content-type"
        ) || "";

        if (!type.includes("application/json")) {

            throw new Error(
                "Request unavailable. Refresh or sign in again."
            );

        }

        const result = await response.json();

        if (!response.ok || result.status === "error") {

            throw new Error(
                result.message || "Subscription request failed."
            );

        }

        return result;

    }

    function formatDate(value) {

        if (!value) return "—";

        const date = new Date(value);

        return Number.isNaN(date.getTime())
            ? "—"
            : date.toLocaleString();

    }

    function updateControls() {

        const paid = (
            currentPlan in levels
            && levels[currentPlan] > 0
        );

        find("mnRenewButton").disabled =
            busy || !loaded || !paid || !!pendingChange;

        find("mnDowngradeButton").disabled =
            busy || !loaded || !paid
            || !!pendingChange || !csrf;

        find("mnCancelButton").disabled =
            busy || !loaded || !paid
            || !!pendingChange || !csrf;

        const reversible = (
            pendingChange
            && pendingChange.status === "pending"
            && ["cancel", "downgrade"].includes(
                pendingChange.change_type
            )
            && new Date(pendingChange.effective_at).getTime()
                > Date.now()
        );

        find("mnReverseButton").hidden = !reversible;

        find("mnReverseButton").disabled =
            busy || !loaded || !reversible || !csrf;

    }

    function populateDowngradePlans() {

        downgrade.replaceChildren();

        for (const [plan, level] of Object.entries(levels)) {

            if (level >= levels[currentPlan]) continue;

            const option = document.createElement("option");

            option.value = plan;

            option.textContent =
                plan.charAt(0).toUpperCase() + plan.slice(1);

            downgrade.appendChild(option);

        }

    }

    function renderHistory(records) {

        const body = find("mnSubscriptionHistoryBody");

        body.replaceChildren();

        if (!Array.isArray(records) || records.length === 0) {

            const row = document.createElement("tr");

            const cell = document.createElement("td");

            cell.colSpan = 4;

            cell.textContent = "No scheduled change history.";

            row.appendChild(cell);

            body.appendChild(row);

            return;

        }

        for (const record of records) {

            const row = document.createElement("tr");

            const values = [
                record.change_type,
                record.target_plan,
                record.status,
                formatDate(record.effective_at)
            ];

            for (const value of values) {

                const cell = document.createElement("td");

                cell.textContent = String(value ?? "—");

                row.appendChild(cell);

            }

            body.appendChild(row);

        }

    }

    async function loadSubscription() {

        loaded = false;

        updateControls();

        try {

            const result = await api(
                "/api/subscriptions/pending-change"
            );

            if (!Object.hasOwn(result, "pending_change")) {

                throw new Error(
                    "Subscription response not recognized."
                );

            }

            pendingChange = result.pending_change;

            if (pendingChange) {

                showMessage(
                    "Scheduled change: "
                    + pendingChange.change_type
                    + " | Target: "
                    + pendingChange.target_plan
                    + " | Status: "
                    + pendingChange.status
                    + " | Effective: "
                    + formatDate(pendingChange.effective_at)
                );

            } else {

                showMessage(
                    "No pending subscription changes."
                );

            }

            loaded = true;

        } catch (error) {

            showMessage(error.message, "error");

        }

        updateControls();

        try {

            const history = await api(
                "/api/subscriptions/change-history"
            );

            const records = history.history
                ?? history.changes
                ?? history.change_history;

            if (!Array.isArray(records)) {

                throw new Error(
                    "History response not recognized."
                );

            }

            renderHistory(records);

        } catch (error) {

            find("mnSubscriptionHistoryBody").textContent =
                "Subscription history unavailable.";

        }

    }

    async function performAction(url, data, confirmation) {

        if (busy || !loaded) return;

        if (!window.confirm(confirmation)) return;

        busy = true;

        updateControls();

        try {

            const result = await api(url, "POST", data);

            await loadSubscription();

            showMessage(
                result.message || "Request completed.",
                "success"
            );

        } catch (error) {

            showMessage(error.message, "error");

        } finally {

            busy = false;

            updateControls();

        }

    }

    find("mnRenewButton").addEventListener("click", () => {

        if (busy || !loaded || pendingChange) return;

        if (!["starter", "growth", "scale"].includes(currentPlan)) {
            return;
        }

        if (!["monthly", "yearly"].includes(billing.value)) {
            return;
        }

        const params = new URLSearchParams({
            plan: currentPlan,
            billing: billing.value
        });

        window.location.assign(
            "/checkout?" + params.toString()
        );

    });

    find("mnDowngradeButton").addEventListener("click", () => {

        if (pendingChange) return;

        const target = downgrade.value;

        if (!(target in levels)) return;

        if (levels[target] >= levels[currentPlan]) return;

        performAction(
            "/api/subscriptions/downgrade",
            { target_plan: target },
            "Schedule this downgrade for your billing period end?"
        );

    });

    find("mnCancelButton").addEventListener("click", () => {

        if (pendingChange) return;

        performAction(
            "/api/subscriptions/cancel",
            {},
            "Cancel at the end of your current billing period?"
        );

    });

    find("mnReverseButton").addEventListener("click", () => {

        if (!pendingChange) return;

        const routes = {
            cancel: "/api/subscriptions/cancel/reverse",
            downgrade: "/api/subscriptions/downgrade/cancel"
        };

        const url = routes[pendingChange.change_type];

        if (!url) return;

        performAction(
            url,
            {},
            "Reverse your scheduled subscription change?"
        );

    });

    populateDowngradePlans();

    updateControls();

    loadSubscription();

});