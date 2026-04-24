from fastapi.testclient import TestClient

from conftest import register_and_login


def test_create_project(client: TestClient) -> None:
    token = register_and_login(client, "alice", "alice@example.com")

    response = client.post(
        "/projects/",
        json={"title": "Project A", "description": "First project"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Project A"
    assert body["description"] == "First project"
    assert "id" in body

def test_forbidden_project_access_returns_403(client: TestClient) -> None:

    alice_token = register_and_login(client, "alice", "alice@example.com")
    bob_token = register_and_login(client, "bob", "bob@example.com")

    create_response = client.post(
        "/projects/",
        json={"title": "Private", "description": "Owned by alice"},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    project_id = create_response.json()["id"]

    response = client.get(
        f"/projects/{project_id}",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert response.status_code == 403

