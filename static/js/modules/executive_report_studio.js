
(() => {
    "use strict";

    const $ = id => document.getElementById(id);

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    ).content;

    let token = null;
    let report = null;
    let busy = false;

    function node(tag, text, className) {

        const element = document.createElement(tag);

        if (text !== undefined) element.textContent = text;
        if (className) element.className = className;

        return element;
    }

    function setBusy(value) {

        busy = value;

        ["generateButton", "sampleButton", "reviewButton", "pdfButton"]
            .forEach(id => { $(id).disabled = value; });
    }

    async function request(action, payload) {

        const response = await fetch(
            "/api/executive-reports/" + action,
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
                data.message || "Report request could not be completed."
            );
        }

        return data;
    }

    function edits() {

        return {
            audience: $("editAudience").value,
            summary: $("editSummary").value.trim(),
            decision: $("editDecision").value.trim(),
            notes: $("editNotes").value.trim()
        };
    }

    function auditView(audit) {

        $("linkedCount").textContent =
            `${audit.linked_findings}/${audit.total_findings}`;

        $("evidenceCount").textContent = audit.evidence_count;
        $("limitations").textContent = audit.limitations;

        const container = $("integrityIssues");
        container.replaceChildren();

        if (!audit.issues.length) {
            container.append(node(
                "p",
                "No configured structural checks raised a warning."
            ));
        }

        audit.issues.forEach(issue => {

            const article = node(
                "article",
                undefined,
                "integrity-issue" +
                    (issue.level === "Review" ? " review" : "")
            );

            article.append(
                node("h4", issue.title),
                node("p", issue.detail)
            );

            container.append(article);
        });
    }

    function applyPreview(value) {

        const audience = $("editAudience").selectedOptions[0].textContent;

        $("reportMeta").textContent =
            "Prepared for: " + audience
            + " | " + report.generated_at.slice(0, 10) + " UTC";

        $("summaryView").textContent =
            value.summary +
            (value.summary !== report.summary ? "\n[User-edited section]" : "");

        $("decisionView").textContent =
            value.decision +
            (value.decision !== report.decision ? "\n[User-edited section]" : "");

        $("notesSection").hidden = !value.notes;
        $("notesView").textContent = value.notes;
    }

    function render(data) {

        token = data.token;
        report = data.report;

        $("emptyState").hidden = true;
        $("results").hidden = false;

        $("reportTitle").textContent = report.report_type + " Report";
        $("reportBusiness").textContent = report.business;

        $("reportObjective").textContent =
            report.objective || "No specific decision objective provided.";

        $("mode").textContent = report.model
            ? report.mode + " | " + report.model
            : report.mode;

        $("notice").hidden = !report.notice;
        $("notice").textContent = report.notice || "";

        $("editAudience").value = report.audience;
        $("editSummary").value = report.summary;
        $("editDecision").value = report.decision;
        $("editNotes").value = "";
        $("reviewStatus").textContent = "";

        applyPreview(edits());

        $("findings").replaceChildren();
        $("matrix").replaceChildren();
        $("evidenceRegister").replaceChildren();

        report.findings.forEach(item => {

            const card = node("article", undefined, "finding");

            card.append(
                node("h4", item.title),
                node("p", "Possible interpretation: " + item.interpretation),
                node(
                    "span",
                    "Evidence references: " + item.evidence_ids.join(", "),
                    "reference"
                ),
                node("p", "Proposed action: " + item.action)
            );

            $("findings").append(card);

            const row = node("tr");

            row.append(
                node("td", item.action),
                node("td", item.priority),
                node("td", item.effort)
            );

            $("matrix").append(row);
        });

        report.evidence.forEach(item => {

            const record = node("article", undefined, "evidence-record");

            record.append(
                node("strong", item.id + " | " + item.label),
                node("p", item.text)
            );

            $("evidenceRegister").append(record);
        });

        auditView(data.integrity);

        $("results").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    $("sampleButton").addEventListener("click", () => {

        $("business").value = "Lahore Clothing Co. - Example";

        $("reportType").value = "performance";
        $("audience").value = "management";

        $("objective").value =
            "Identify the next priorities for sustainable online growth.";

        $("context").value =
            "This fictional online clothing business has reported "
            + "increasing customer inquiries but struggles with "
            + "delivery delays, advertising costs and repeat purchases. "
            + "Management wants to understand which areas require attention.";

        $("evidence").value =
            "Monthly revenue, November: PKR 450000\n"
            + "Customer feedback: Delivery delays reported\n"
            + "Marketing: Rising advertising expenses reported\n"
            + "Inventory: Occasional delays from suppliers";

        $("ai").checked = false;

        $("status").textContent =
            "Fictional example loaded. You can edit all input fields.";
    });

    $("reportForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        setBusy(true);

        $("status").textContent = "Preparing your executive report...";

        try {

            const data = await request("generate", {
                business: $("business").value.trim(),
                report_type: $("reportType").value,
                audience: $("audience").value,
                objective: $("objective").value.trim(),
                context: $("context").value.trim(),
                evidence: $("evidence").value.trim(),
                ai: $("ai").checked
            });

            render(data);

            $("status").textContent = "Executive report prepared.";

        } catch (error) {

            $("status").textContent = error.message;

        } finally {

            setBusy(false);
        }
    });

    $("reviewButton").addEventListener("click", async () => {

        if (busy || !token) return;

        setBusy(true);
        $("reviewStatus").textContent = "Reviewing edited sections...";

        try {

            const data = await request("review", {
                token,
                edits: edits()
            });

            applyPreview(data.edits);
            auditView(data.integrity);

            $("reviewStatus").textContent =
                "Edits applied. Review integrity findings before export.";

        } catch (error) {

            $("reviewStatus").textContent = error.message;

        } finally {

            setBusy(false);
        }
    });

    $("pdfButton").addEventListener("click", async () => {

        if (busy || !token) return;

        setBusy(true);

        $("pdfButton").textContent = "Preparing PDF...";

        try {

            const review = await request("review", {
                token,
                edits: edits()
            });

            applyPreview(review.edits);
            auditView(review.integrity);

            const response = await fetch(
                "/api/executive-reports/pdf",
                {
                    method: "POST",
                    credentials: "same-origin",
                    cache: "no-store",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrf
                    },
                    body: JSON.stringify({
                        token,
                        edits: edits()
                    })
                }
            );

            if (
                !response.ok ||
                !(response.headers.get("Content-Type") || "")
                    .includes("application/pdf")
            ) {
                const error = await response.json().catch(() => ({}));

                throw new Error(
                    error.message || "PDF export unavailable."
                );
            }

            const url = URL.createObjectURL(await response.blob());

            const link = document.createElement("a");

            link.href = url;
            link.download = "MarketNova_Executive_Report.pdf";

            document.body.append(link);
            link.click();
            link.remove();

            setTimeout(() => URL.revokeObjectURL(url), 3000);

            $("reviewStatus").textContent = "PDF export completed.";

        } catch (error) {

            $("reviewStatus").textContent = error.message;

            alert(error.message);

        } finally {

            $("pdfButton").textContent = "Download PDF";

            setBusy(false);
        }
    });

})();
