from fastapi.testclient import TestClient

from conftest import register_and_login


def test_register_and_login(client: TestClient) -> None:
    token = register_and_login(client, "alice", "alice@example.com")
    assert token


def test_unauthorized_access_returns_401(client: TestClient) -> None:
    response = client.get("/projects/")
    assert response.status_code == 401
