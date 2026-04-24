from fastapi.testclient import TestClient

from conftest import create_project, create_story, register_and_login


def test_create_task(client: TestClient) -> None:
    token = register_and_login(client, "alice", "alice@example.com")
    project_id = create_project(client, token)
    story_id = create_story(client, token, project_id)

    response = client.post(
        f"/tasks/story/{story_id}",
        json={
            "title": "Task 1",
            "description": "Implement API",
            "status": "ToDo",
            "assigned_to": None,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["story_id"] == story_id
    assert body["title"] == "Task 1"

def test_forbidden_task_access_returns_403(client: TestClient) -> None:

    alice_token = register_and_login(client, "alice", "alice@example.com")
    bob_token = register_and_login(client, "bob", "bob@example.com")
    project_id = create_project(client, alice_token)
    story_id = create_story(client, alice_token, project_id)

    response = client.get(
        f"/tasks/story/{story_id}",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert response.status_code == 403

