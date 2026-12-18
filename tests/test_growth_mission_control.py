
import inspect
import json

import pytest

from flask import Flask

from services import growth_mission_control as engine


def configuration():

    return engine.normalize({
        "business": "Example Business",
        "context": "An online store wants to validate a new market.",
        "objective": "Test expansion feasibility.",
        "stage": "early",
        "goal": "expansion",
        "start": "2026-12-21",
        "horizon": 60,
        "capacity": 15,
        "ai": False
    })


def test_independent_growth_plan():

    state = engine.create(configuration())

    plan = engine.view(state)

    assert len(plan["tasks"]) == 8
    assert plan["completed"] == 0
    assert plan["baseline_finish"] == plan["finish"]
    assert plan["total_effort"] == 62


def test_required_dependencies_preserved():

    state = engine.create(configuration())

    plan = engine.view(state)

    items = {
        task["id"]: task
        for task in plan["tasks"]
    }

    for task in plan["tasks"]:

        for dependency in task["dependencies"]:

            assert (
                task["planned"]["start"]
                >= items[dependency]["planned"]["end"]
            )


def test_delay_moves_completion_date():

    state = engine.create(configuration())

    engine.revise(state, {
        "task_id": "A",
        "capacity": 15,
        "hours": 6,
        "delay": 14
    })

    plan = engine.view(state)

    assert plan["shift_days"] >= 14
    assert plan["finish"] > plan["baseline_finish"]


def test_capacity_improves_schedule():

    state = engine.create(configuration())

    engine.revise(state, {
        "task_id": "A",
        "capacity": 30,
        "hours": 6,
        "delay": 0
    })

    plan = engine.view(state)

    assert plan["finish"] < plan["baseline_finish"]


def test_locked_milestone_cannot_be_completed():

    state = engine.create(configuration())

    with pytest.raises(ValueError):

        engine.complete(
            state,
            "D",
            "Experiment ready."
        )


def test_completion_unlocks_dependencies():

    state = engine.create(configuration())

    engine.complete(
        state,
        "A",
        "Business baseline documented."
    )

    plan = engine.view(state)

    items = {
        task["id"]: task
        for task in plan["tasks"]
    }

    assert items["A"]["status"] == "Complete"
    assert items["B"]["status"] == "Ready"
    assert items["C"]["status"] == "Ready"
    assert items["D"]["status"] == "Locked"


def test_reopen_clears_downstream_progress():

    state = engine.create(configuration())

    engine.complete(state, "A", "Baseline documented.")
    engine.complete(state, "B", "Demand evidence collected.")
    engine.complete(state, "C", "Operational readiness checked.")
    engine.complete(state, "D", "Pilot plan approved.")

    engine.reopen(state, "A")

    assert state["done"] == {}


def test_scenario_reset_preserves_completion():

    state = engine.create(configuration())

    engine.complete(state, "A", "Baseline documented.")

    engine.revise(state, {
        "task_id": "B",
        "capacity": 10,
        "hours": 12,
        "delay": 7
    })

    engine.reset_scenario(state)

    plan = engine.view(state)

    assert plan["completed"] == 1
    assert plan["shift_days"] == 0


def test_invalid_capacity_rejected():

    state = engine.create(configuration())

    with pytest.raises(ValueError):

        engine.revise(state, {
            "task_id": "A",
            "capacity": 0,
            "hours": 6,
            "delay": 0
        })


def test_weekend_not_scheduled():

    config = configuration()

    config["start"] = "2026-12-19"

    state = engine.create(config)

    plan = engine.view(state)

    assert plan["tasks"][0]["planned"]["start"] == "2026-12-21"


def test_ai_structure_preserves_dependencies():

    tasks = engine.base_tasks(configuration())

    payload = json.dumps({
        "tasks": [
            {
                "id": task["id"],
                "title": task["title"],
                "action": task["action"],
                "gate": task["gate"]
            }
            for task in tasks
        ]
    })

    result = engine.parse_ai(payload, tasks)

    assert result == tasks


def test_untrusted_ai_tasks_rejected():

    tasks = engine.base_tasks(configuration())

    with pytest.raises(ValueError):

        engine.parse_ai(
            '{"tasks": [{"id": "UNKNOWN"}]}',
            tasks
        )


def test_user_bound_state():

    app = Flask(__name__)
    app.secret_key = "test-only-secret"

    with app.app_context():

        state = engine.create(configuration())

        token = engine.save(state, 1)

        assert engine.load(token, 1)["config"]["business"]

        with pytest.raises(ValueError):
            engine.load(token, 2)

        with pytest.raises(ValueError):
            engine.load(token + "x", 1)


def test_get_page_uses_existing_render_helper(monkeypatch):

    import final_tools_routes as routes

    app = Flask(__name__)

    def render(name):

        assert name == "growth-roadmap"

        return "<h1>Growth Mission Control</h1>"

    monkeypatch.setattr(routes, "render_tool", render)

    with app.test_request_context(
        "/growth-roadmap",
        method="GET"
    ):

        response = inspect.unwrap(routes.growth_roadmap)()

        assert response.status_code == 200
        assert b"Growth Mission Control" in response.get_data()
        assert response.headers["Cache-Control"] == "no-store, private"
