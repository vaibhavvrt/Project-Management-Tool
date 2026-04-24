from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

from app.dependencies import get_db
from app.main import app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(test_engine)

    def override_get_db() -> Generator[Session, None, None]:
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def register_and_login(client: TestClient, username: str, email: str) -> str:
    client.post(
        "/auth/register",
        json={
            "username": username,
            "email": email,
            "password": "password123",
            "role": "member",
        },
    )
    login_response = client.post(
        "/auth/login",
        data={"username": username, "password": "password123"},
    )
    return login_response.json()["access_token"]


def create_project(client: TestClient, token: str, title: str = "Project A") -> int:
    response = client.post(
        "/projects/",
        json={"title": title, "description": "Project for testing"},
        headers={"Authorization": f"Bearer {token}"},
    )
    return response.json()["id"]


def create_story(client: TestClient, token: str, project_id: int, title: str = "Story 1") -> int:
    response = client.post(
        f"/stories/project/{project_id}",
        json={"title": title, "description": "Story for testing", "status": "ToDo"},
        headers={"Authorization": f"Bearer {token}"},
    )
    return response.json()["id"]
