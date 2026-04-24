from fastapi.testclient import TestClient

from conftest import create_project, register_and_login


def test_create_story(client: TestClient) -> None:
    token = register_and_login(client, "alice", "alice@example.com")
    project_id = create_project(client, token)

    response = client.post(
        f"/stories/project/{project_id}",
        json={
            "title": "Story 1",
            "description": "As a user, I can do X",
            "status": "ToDo",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["project_id"] == project_id
    assert body["title"] == "Story 1"

def test_forbidden_story_access_returns_403(client: TestClient) -> None:

    alice_token = register_and_login(client, "alice", "alice@example.com")
    bob_token = register_and_login(client, "bob", "bob@example.com")
    project_id = create_project(client, alice_token)

    response = client.get(
        f"/stories/project/{project_id}",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert response.status_code == 403

