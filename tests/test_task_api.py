import pytest
from fastapi.testclient import TestClient

from backend.api.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_create_and_get_task(client) -> None:
    response = client.post("/api/tasks", json={"objective": "Analyze requirements and build a verified report"})
    assert response.status_code == 201
    task = response.json()
    assert len(task["plan"]["subtasks"]) == 3

    detail = client.get(f"/api/tasks/{task['id']}")
    assert detail.status_code == 200
    assert detail.json()["objective"] == task["objective"]


def test_task_list_and_unknown_task(client) -> None:
    assert client.get("/api/tasks").status_code == 200
    assert client.get("/api/tasks/unknown").status_code == 404
