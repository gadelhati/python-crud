from unittest.mock import patch

from fastapi import status
from sqlalchemy.exc import OperationalError

from app.config import settings


def test_health_live_returns_alive(client):
    response = client.get(f"/api/v{settings.api_version}/health/live")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"status": "alive"}


def test_health_live_does_not_require_database(client):
    with patch(
        "app.routers.base._check_readiness",
        side_effect=OperationalError("SELECT 1", {}, Exception()),
    ):
        response = client.get(f"/api/v{settings.api_version}/health/live")

    assert response.status_code == status.HTTP_200_OK


def test_health_ready_returns_ready(client):
    response = client.get(f"/api/v{settings.api_version}/health/ready")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "status": "ready",
        "checks": {
            "database": "ok",
            "migrations": "ok",
        },
    }


def test_health_ready_returns_503_when_database_fails(client):
    with patch(
        "app.routers.base._check_readiness",
        side_effect=OperationalError("SELECT 1", {}, Exception()),
    ):
        response = client.get(f"/api/v{settings.api_version}/health/ready")

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json() == {
        "code": 503,
        "status": "Service Unavailable",
        "message": "A solicitação não pôde ser processada.",
    }


def test_health_ready_does_not_expose_internal_errors(client):
    with patch(
        "app.routers.base._check_readiness",
        side_effect=RuntimeError("Sensitive database information"),
    ):
        response = client.get(f"/api/v{settings.api_version}/health/ready")

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert "Sensitive database information" not in response.text
