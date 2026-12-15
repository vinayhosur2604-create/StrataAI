from fastapi.testclient import TestClient

from app.main import app, _extract_complete_html, _is_build_request


client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_get_task():
    response = client.post("/api/tasks", json={"objective": "Build a calculator"})
    assert response.status_code == 202
    task = response.json()
    assert task["objective"] == "Build a calculator"
    assert task["status"] in {"queued", "running", "completed"}

    detail = client.get(f"/api/tasks/{task['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == task["id"]


def test_unknown_task_returns_404():
    response = client.get("/api/tasks/not-a-real-task")
    assert response.status_code == 404


def test_snake_task_creates_playable_artifact():
    response = client.post("/api/tasks", json={"objective": "Build a playable Snake game"})
    assert response.status_code == 202
    task_id = response.json()["id"]

    for _ in range(20):
        detail = client.get(f"/api/tasks/{task_id}").json()
        if detail["status"] in {"completed", "failed"}:
            break

    assert detail["status"] == "completed"
    assert detail["artifact_url"] == f"/artifacts/{task_id}/snake.html"

    artifact = client.get(detail["artifact_url"])
    assert artifact.status_code == 200
    assert "<title>Snake Game</title>" in artifact.text
    assert "<canvas" in artifact.text


def test_generic_build_request_is_detected():
    assert _is_build_request("Build a todo app")
    assert _is_build_request("Create a weather dashboard")
    assert not _is_build_request("Explain photosynthesis")


def test_complete_html_is_extracted():
    content = "```html\n<!DOCTYPE html><html><body>ok</body></html>\n```"
    assert _extract_complete_html(content).startswith("<!DOCTYPE html>")


def test_html_without_doctype_is_normalized():
    content = "<html><body><button>Run</button></body></html>"
    assert _extract_complete_html(content).startswith("<!DOCTYPE html>")


def test_empty_objective_is_rejected():
    response = client.post("/api/tasks", json={"objective": "   "})
    assert response.status_code == 422


def test_calculator_task_creates_artifact():
    response = client.post("/api/tasks", json={"objective": "Build a simple calculator"})
    assert response.status_code == 202
    task_id = response.json()["id"]

    for _ in range(20):
        detail = client.get(f"/api/tasks/{task_id}").json()
        if detail["status"] in {"completed", "failed"}:
            break

    assert detail["status"] == "completed"
    assert detail["artifact_url"] == f"/artifacts/{task_id}/calculator.html"

    artifact = client.get(detail["artifact_url"])
    assert artifact.status_code == 200
    assert "<title>Calculator</title>" in artifact.text
