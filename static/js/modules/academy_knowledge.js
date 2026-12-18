
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    const cards = Array.from(document.querySelectorAll("[data-card]"));

    let lastReport = null;
    let busy = false;

    function element(tag, text, className) {
        const node = document.createElement(tag);
        if (typeof text === "string") node.textContent = text;
        if (className) node.className = className;
        return node;
    }

    function download(title, content) {

        const blob = new Blob([content], {
            type: "text/plain;charset=utf-8"
        });

        const url = URL.createObjectURL(blob);
        const link = element("a");

        link.href = url;
        link.download = title.replace(/[^a-z0-9]+/gi, "-") + ".txt";

        document.body.append(link);
        link.click();
        link.remove();

        setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    function filterLibrary() {

        const query = $("query").value.trim().toLowerCase();

        const words = query.split(/\s+/).filter(Boolean);

        let count = 0;

        cards.forEach(card => {

            const text = card.textContent.toLowerCase();

            const match = words.every(word => text.includes(word));

            card.hidden = !match;

            if (match) count++;
        });

        $("count").textContent = `${count} resources`;
        $("emptyLibrary").hidden = count !== 0;
    }

    function showLibrary() {

        $("mode").value = "library";

        $("liveResults").hidden = true;
        $("librarySection").hidden = false;

        updateMode();

        filterLibrary();
    }

    function updateMode() {

        const mode = $("mode").value;
        const isLibrary = mode === "library";

        $("businessPanel").hidden = mode !== "apply";
        $("consentPanel").hidden = isLibrary;

        $("language").disabled = isLibrary;
        $("level").disabled = isLibrary;

        $("searchButton").textContent = isLibrary
            ? "Explore Knowledge"
            : "Research & Learn";
    }

    function sourceReference(ids) {
        return "References: " + ids.map(id => "[" + id + "]").join(" ");
    }

    function renderSection(container, item) {

        const card = element("article", undefined, "finding");

        card.append(
            element("h3", item.title),
            element("p", item.text),
            element("small", sourceReference(item.references), "references")
        );

        container.append(card);
    }

    function renderQuiz(container, item) {

        const card = element("article", undefined, "quiz-card");

        card.append(element("h3", item.question));

        const buttons = element("div", undefined, "quiz");
        const feedback = element("p", undefined, "feedback");

        item.options.forEach((option, index) => {

            const button = element("button", option, "option");
            button.type = "button";

            button.addEventListener("click", () => {

                const correct = index === item.correct;

                for (const child of buttons.children) {
                    child.classList.remove("correct", "incorrect");
                }

                button.classList.add(correct ? "correct" : "incorrect");

                feedback.textContent = correct
                    ? "Correct. " + item.explanation
                    : "Not quite. Try again.";
            });

            buttons.append(button);
        });

        card.append(
            buttons,
            feedback,
            element("small", sourceReference(item.references))
        );

        container.append(card);
    }

    function render(report) {

        lastReport = report;

        $("librarySection").hidden = true;
        $("liveResults").hidden = false;

        $("liveTitle").textContent = report.title;

        $("researchMeta").textContent =
            `${report.sources.length} matched source links | ` +
            `AI model: ${report.model || "Configured research provider"}`;

        $("findings").replaceChildren();
        $("liveNotes").replaceChildren();
        $("sources").replaceChildren();
        $("liveQuiz").replaceChildren();

        report.findings.forEach(item => renderSection($("findings"), item));
        report.notes.forEach(item => renderSection($("liveNotes"), item));

        report.sources.forEach(source => {

            const card = element("div", undefined, "source");

            const link = element(
                "a",
                `[${source.id}] ${source.title}`
            );

            link.href = source.url;
            link.target = "_blank";
            link.rel = "noopener noreferrer";

            card.append(
                link,
                element("small", source.date
                    ? "Reported publication date: " + source.date
                    : "Publication date not available")
            );

            $("sources").append(card);
        });

        report.quiz.forEach(item => renderQuiz($("liveQuiz"), item));

        if (!report.quiz.length) {
            $("liveQuiz").append(element(
                "p",
                "No suitable source-linked quiz was generated."
            ));
        }

        $("applicationPanel").hidden = !report.application;
        $("application").textContent = report.application || "";
        $("limitations").textContent = report.limitations;

        $("liveResults").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    $("mode").addEventListener("change", () => {

        updateMode();

        if ($("mode").value === "library") showLibrary();
    });

    $("query").addEventListener("input", () => {
        if ($("mode").value === "library") filterLibrary();
    });

    document.querySelectorAll("[data-search]").forEach(button => {

        button.addEventListener("click", () => {

            $("query").value = button.dataset.search;

            if ($("mode").value === "library") {
                showLibrary();
                $("librarySection").scrollIntoView({behavior: "smooth"});
            } else {
                $("query").focus();
            }
        });
    });

    document.querySelectorAll("[data-quiz]").forEach(quiz => {

        quiz.querySelectorAll("[data-choice]").forEach(button => {

            button.addEventListener("click", () => {

                const correct = button.dataset.choice === quiz.dataset.answer;

                quiz.querySelectorAll("[data-choice]").forEach(item => {
                    item.classList.remove("correct", "incorrect");
                });

                button.classList.add(correct ? "correct" : "incorrect");

                quiz.querySelector(".feedback").textContent = correct
                    ? "Correct. " + quiz.dataset.explanation
                    : "Not quite. Try again.";
            });
        });
    });

    document.querySelectorAll(".export-notes").forEach(button => {

        button.addEventListener("click", () => {

            const card = button.closest(".lesson");
            const title = card.querySelector("h3").textContent;

            const notes = Array.from(
                card.querySelectorAll(".note-list li"),
                item => "- " + item.textContent
            );

            const source = card.querySelector(".source-link");

            download(title, [
                "MARKETNOVA AI ACADEMY",
                title,
                card.querySelector(".author").textContent,
                "",
                ...notes,
                "",
                "Source: " + source.textContent,
                source.href,
                "",
                "Original study summary. Consult the linked source."
            ].join("\n"));
        });
    });

    $("downloadLive").addEventListener("click", () => {

        if (!lastReport) return;

        const lines = [
            "MARKETNOVA AI ACADEMY",
            lastReport.title,
            "",
            "REVISION NOTES",
            ""
        ];

        lastReport.notes.forEach(item => {
            lines.push(item.title, item.text,
                sourceReference(item.references), "");
        });

        lines.push("VIVA AND REVISION QUESTIONS", "");

        lastReport.quiz.forEach(item => {

            lines.push(
                "Q: " + item.question,
                "Answer: " + item.options[item.correct],
                item.explanation,
                sourceReference(item.references),
                ""
            );
        });

        lines.push("REFERENCE LINKS");

        lastReport.sources.forEach(source => {
            lines.push(`[${source.id}] ${source.title}`, source.url, "");
        });

        lines.push(lastReport.limitations);

        download(lastReport.title, lines.join("\n"));
    });

    $("backLibrary").addEventListener("click", showLibrary);

    $("researchForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        if ($("mode").value === "library") {

            showLibrary();

            $("librarySection").scrollIntoView({behavior: "smooth"});

            return;
        }

        const query = $("query").value.trim();
        const business = $("business").value.trim();

        if (query.length < 2) {
            $("status").textContent = "Enter a marketing question.";
            return;
        }

        if ($("mode").value === "apply" && !business) {
            $("status").textContent = "Describe the business first.";
            return;
        }

        if (!$("consent").checked) {
            $("status").textContent = "Please confirm research permission.";
            return;
        }

        busy = true;

        $("searchButton").disabled = true;
        $("mode").disabled = true;
        $("status").textContent =
            "Researching public sources and preparing learning notes...";

        try {

            const response = await fetch("/api/academy-research/live", {

                method: "POST",
                credentials: "same-origin",
                cache: "no-store",

                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": document.querySelector(
                        'meta[name="csrf-token"]'
                    ).content
                },

                body: JSON.stringify({
                    query,
                    business,
                    mode: $("mode").value,
                    level: $("level").value,
                    language: $("language").value,
                    consent: true
                })
            });

            const data = await response.json().catch(() => ({}));

            if (!response.ok || !data.success) {
                throw new Error(data.message || "Live research unavailable.");
            }

            render(data.report);

            $("status").textContent = "Research and study notes ready.";

        } catch (error) {

            $("status").textContent =
                error.message + " You can still use the curated library.";

        } finally {

            busy = false;

            $("searchButton").disabled = false;
            $("mode").disabled = false;
        }
    });

    updateMode();
    filterLibrary();

});
