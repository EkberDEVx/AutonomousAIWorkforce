from fastapi.testclient import TestClient

from backend.api.main import app


def test_autonomous_goal_api_and_registry() -> None:
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.json()["phase"] == "6"
        agents = client.get("/api/autonomy/agents")
        assert agents.status_code == 200
        assert any(agent["id"] == "coding" for agent in agents.json())

        goal = client.post("/api/autonomy/goals", json={"objective": "Create a Python Fibonacci project with unit tests and README"})
        assert goal.status_code == 201
        payload = goal.json()
        assert payload["master_state"] in {"PLAN_REVIEW", "PLANNING", "ANALYZING"}
        assert len(payload["plan"]["subtasks"]) == 4


def test_autonomy_approval_api_blocks_unknown_action() -> None:
    with TestClient(app) as client:
        response = client.post("/api/autonomy/approvals/unknown/publish")
        assert response.status_code == 400
