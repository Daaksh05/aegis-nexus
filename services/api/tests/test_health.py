from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.health import neo4j_ready, postgres_ready
from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def test_health_does_not_depend_on_backing_services(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_when_all_services_are_up(client: TestClient) -> None:
    app.dependency_overrides[neo4j_ready] = lambda: True
    app.dependency_overrides[postgres_ready] = lambda: True

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "services": {"neo4j": True, "postgres": True}}


@pytest.mark.parametrize(("neo4j", "postgres"), [(False, True), (True, False), (False, False)])
def test_not_ready_reports_each_service(client: TestClient, neo4j: bool, postgres: bool) -> None:
    app.dependency_overrides[neo4j_ready] = lambda: neo4j
    app.dependency_overrides[postgres_ready] = lambda: postgres

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "services": {"neo4j": neo4j, "postgres": postgres},
    }
