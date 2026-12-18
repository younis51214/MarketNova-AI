
(() => {

    "use strict";

    const $ = id => document.getElementById(id);

    const csrf = document.querySelector(
        'meta[name="csrf-token"]'
    ).content;

    let token = null;
    let plan = null;
    let busy = false;

    const DAY = 86400000;

    function element(tag, value, className) {

        const e = document.createElement(tag);

        if (value !== undefined) e.textContent = value;
        if (className) e.className = className;

        return e;
    }

    function dateValue(value) {
        return Date.parse(value + "T00:00:00Z");
    }

    function dateLabel(value) {

        return new Date(dateValue(value)).toLocaleDateString(
            "en-GB",
            {
                day: "numeric",
                month: "short",
                timeZone: "UTC"
            }
        );
    }

    function setBusy(value) {

        busy = value;

        ["generate", "sample", "simulate", "reset"].forEach(
            id => { $(id).disabled = value; }
        );

        document.querySelectorAll(".task-action").forEach(
            button => { button.disabled = value; }
        );
    }

    async function request(action, payload) {

        const response = await fetch(
            "/api/growth-mission/" + action,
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
                data.message || "Roadmap request failed."
            );
        }

        return data;
    }

    function taskLabels(ids) {

        if (!ids.length) return "None";

        return ids.map(
            id => {
                const task = plan.tasks.find(x => x.id === id);
                return task ? task.title : id;
            }
        ).join(" / ");
    }

    function renderTimeline() {

        const head = $("timelineHead");
        const body = $("timelineBody");

        head.replaceChildren();
        body.replaceChildren();

        const start = dateValue(plan.start);

        const end = Math.max(
            dateValue(plan.finish),
            dateValue(plan.baseline_finish),
            dateValue(plan.target)
        );

        const span = Math.max(
            1,
            Math.ceil((end - start) / DAY) + 1
        );

        const interval = Math.max(1, Math.ceil(span / 8));

        const header = element("tr");

        header.append(element("th", "Milestone"));

        const intervals = [];

        for (let i = 0; i < 8; i++) {

            const a = start + i * interval * DAY;
            const b = a + (interval - 1) * DAY;

            intervals.push([a, b]);

            const formatted = new Date(a).toISOString().slice(0, 10);

            header.append(
                element("th", dateLabel(formatted), "date-cell")
            );
        }

        head.append(header);

        function intersects(range, a, b) {

            return dateValue(range.start) <= b
                && dateValue(range.end) >= a;
        }

        plan.tasks.forEach(task => {

            const row = element("tr");
            const name = element("td", task.id + " - " + task.title, "task-name");

            name.append(
                element(
                    "small",
                    dateLabel(task.planned.start) + " - "
                    + dateLabel(task.planned.end)
                )
            );

            row.append(name);

            intervals.forEach(([a, b]) => {

                const cell = element("td", undefined, "date-cell");

                const baseline = element(
                    "div",
                    undefined,
                    "bar" + (intersects(task.baseline, a, b) ? " original" : "")
                );

                const revised = element(
                    "div",
                    undefined,
                    "bar" + (intersects(task.planned, a, b) ? " revised" : "")
                );

                baseline.title =
                    "Original: " + task.baseline.start
                    + " to " + task.baseline.end;

                revised.title =
                    "Revised: " + task.planned.start
                    + " to " + task.planned.end;

                cell.append(baseline, revised);
                row.append(cell);
            });

            body.append(row);
        });
    }

    function selectedTask() {

        return plan.tasks.find(
            item => item.id === $("scenarioTask").value
        );
    }

    function updateScenarioFields() {

        const task = selectedTask();

        if (!task) return;

        $("scenarioHours").value = task.estimated_hours;
        $("scenarioDelay").value = task.delay;

        $("dependencyImpact").textContent =
            task.downstream.length
                ? task.title + " has " + task.downstream.length
                  + " downstream milestones that depend on it: "
                  + taskLabels(task.downstream)
                : task.title + " has no downstream prerequisite dependencies.";
    }

    async function action(name, payload) {

        if (busy || !token) return;

        setBusy(true);

        $("actionStatus").textContent = "Updating roadmap...";

        try {

            const data = await request(name, {
                token,
                ...payload
            });

            render(data);

            $("actionStatus").textContent =
                "Roadmap updated successfully.";

        } catch (error) {

            $("actionStatus").textContent = error.message;

        } finally {

            setBusy(false);
        }
    }

    function renderBoard() {

        const container = $("taskBoard");

        container.replaceChildren();

        plan.tasks.forEach(task => {

            const card = element(
                "article",
                undefined,
                "task-card " + task.status.toLowerCase()
            );

            const top = element("div", undefined, "task-top");

            top.append(
                element("span", task.id, "task-id"),
                element(
                    "strong",
                    task.status,
                    task.status.toLowerCase() + "-label"
                )
            );

            card.append(
                top,
                element("h3", task.title),
                element("p", task.action),
                element(
                    "p",
                    "Planned: " + task.planned.start + " to "
                    + task.planned.end + " | "
                    + task.estimated_hours + " team hours",
                    "dates"
                ),
                element(
                    "p",
                    "Prerequisites: " + taskLabels(task.dependencies)
                )
            );

            const gate = element("div", undefined, "gate");

            gate.append(
                element("strong", "Completion gate"),
                element("p", task.gate)
            );

            card.append(gate);

            if (task.status === "Ready") {

                const label = element("label", "Record actual completion evidence");

                const input = element("textarea");

                input.id = "completion-" + task.id;
                input.maxLength = 500;
                input.rows = 2;

                label.htmlFor = input.id;

                input.placeholder = "Describe what was actually completed.";

                const complete = element(
                    "button",
                    "Complete Milestone",
                    "primary task-action"
                );

                complete.type = "button";

                complete.addEventListener("click", () => {

                    const note = input.value.trim();

                    if (note.length < 5) {

                        input.setCustomValidity(
                            "Describe the actual completed outcome."
                        );

                        input.reportValidity();
                        return;
                    }

                    input.setCustomValidity("");

                    action("complete", {
                        task_id: task.id,
                        note
                    });
                });

                input.addEventListener(
                    "input",
                    () => input.setCustomValidity("")
                );

                card.append(label, input, complete);

            } else if (task.status === "Complete") {

                card.append(element(
                    "p",
                    "Self-reported outcome: " + task.completion_note
                ));

                const reopen = element(
                    "button",
                    "Reopen & Reset Dependent Progress",
                    "secondary task-action"
                );

                reopen.type = "button";

                reopen.addEventListener("click", () => {

                    if (window.confirm(
                        "Reopen this milestone and clear completion records "
                        + "for its dependent milestones?"
                    )) {
                        action("reopen", {task_id: task.id});
                    }
                });

                card.append(reopen);

            } else {

                card.append(element(
                    "p",
                    "Waiting for: " + taskLabels(task.unresolved)
                ));
            }

            container.append(card);
        });
    }

    function render(data) {

        const priorTask = $("scenarioTask").value;

        token = data.token;
        plan = data.plan;

        $("results").hidden = false;

        $("missionName").textContent = plan.business + " - Growth Mission";
        $("missionObjective").textContent = plan.objective;

        $("model").textContent =
            plan.mode + (plan.model ? " | " + plan.model : "");

        $("notice").hidden = !plan.notice;
        $("notice").textContent = plan.notice || "";

        $("completed").textContent =
            plan.completed + "/" + plan.tasks.length;

        $("progress").max = plan.tasks.length;
        $("progress").value = plan.completed;

        $("effort").textContent = plan.total_effort + "h";

        $("effortDetail").textContent =
            plan.capacity + " available team hours/week";

        $("finish").textContent = dateLabel(plan.finish);

        $("target").textContent =
            "Target: " + plan.target;

        $("withinTarget").textContent =
            plan.within_target + "/" + plan.tasks.length;

        $("deadlineDifference").textContent =
            plan.deadline_difference > 0
                ? plan.deadline_difference + " days beyond target"
                : "All planned work fits within the target";

        $("deadlineStatus").textContent =
            plan.deadline_difference > 0
                ? "Schedule exceeds target"
                : "Schedule fits target";

        $("deadlineStatus").classList.toggle(
            "warning",
            plan.deadline_difference > 0
        );

        $("originalFinish").textContent = plan.baseline_finish;
        $("revisedFinish").textContent = plan.finish;

        $("shift").textContent =
            plan.shift_days > 0
                ? "+" + plan.shift_days + " days"
                : plan.shift_days + " days";

        $("scenarioCapacity").value = plan.capacity;

        $("scenarioTask").replaceChildren();

        plan.tasks.forEach(task => {

            const option = element(
                "option",
                task.id + " - " + task.title
            );

            option.value = task.id;

            $("scenarioTask").append(option);
        });

        if (plan.tasks.some(task => task.id === priorTask)) {
            $("scenarioTask").value = priorTask;
        }

        $("bottleneck").textContent = plan.bottleneck.title;

        $("bottleneckDetail").textContent =
            plan.bottleneck.affected
            + " downstream milestones depend on this activity.";

        $("chain").replaceChildren();

        plan.dependency_chain.task_ids.forEach(
            (id, index) => {

                if (index) {
                    $("chain").append(element("b", ">"));
                }

                const task = plan.tasks.find(item => item.id === id);

                const label = element("span", id);

                label.title = task.title;

                $("chain").append(label);
            }
        );

        $("chainHours").textContent =
            plan.dependency_chain.hours
            + " estimated hours in the longest dependency chain.";

        const next = plan.tasks.find(
            task => task.status === "Ready"
        );

        $("nextMilestone").textContent =
            next
                ? next.title + " - " + next.action
                : "All milestones have been marked complete.";

        updateScenarioFields();
        renderTimeline();
        renderBoard();
    }

    const today = new Date();

    $("start").value =
        today.getFullYear() + "-"
        + String(today.getMonth() + 1).padStart(2, "0") + "-"
        + String(today.getDate()).padStart(2, "0");

    $("sample").addEventListener("click", () => {

        $("business").value = "Lahore Clothing Co. - Example";
        $("stage").value = "early";
        $("goal").value = "expansion";
        $("capacity").value = 15;
        $("horizon").value = 60;

        $("objective").value =
            "Validate online business expansion into a new city.";

        $("context").value =
            "Fictional clothing store selling primarily through social media. "
            + "The team wants to expand online sales into another city "
            + "but has limited operating time and needs to verify customer "
            + "demand, delivery reliability and marketing effectiveness.";

        $("ai").checked = false;

        $("status").textContent =
            "Fictional example loaded. All fields are editable.";
    });

    $("missionForm").addEventListener("submit", async event => {

        event.preventDefault();

        if (busy) return;

        setBusy(true);

        $("status").textContent = "Building your growth execution plan...";

        try {

            const data = await request("generate", {
                business: $("business").value,
                context: $("context").value,
                objective: $("objective").value,
                goal: $("goal").value,
                stage: $("stage").value,
                start: $("start").value,
                horizon: Number($("horizon").value),
                capacity: Number($("capacity").value),
                ai: $("ai").checked
            });

            render(data);

            $("status").textContent = "Growth roadmap generated.";

            $("results").scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        } catch (error) {

            $("status").textContent = error.message;

        } finally {

            setBusy(false);
        }
    });

    $("scenarioTask").addEventListener(
        "change",
        updateScenarioFields
    );

    $("simulate").addEventListener("click", () => {

        const fields = [
            $("scenarioCapacity"),
            $("scenarioHours"),
            $("scenarioDelay")
        ];

        for (const field of fields) {

            if (
                field.value === ""
                || !field.checkValidity()
                || !Number.isInteger(Number(field.value))
            ) {

                $("actionStatus").textContent =
                    "Enter valid whole-number scenario values.";

                field.reportValidity();

                return;
            }
        }

        action("revise", {
            task_id: $("scenarioTask").value,
            capacity: Number($("scenarioCapacity").value),
            hours: Number($("scenarioHours").value),
            delay: Number($("scenarioDelay").value)
        });
    });

    $("reset").addEventListener("click", () => {
        action("reset", {});
    });

})();
