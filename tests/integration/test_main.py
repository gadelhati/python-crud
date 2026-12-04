import pytest
from fastapi import Request, status

from app.config import settings
from app.handlers.exceptions import service_error_handler
from app.services.base import ServiceError

pytestmark = pytest.mark.integration


def test_application_exposes_openapi_and_versioned_health(client) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200

    schema = response.json()
    paths = schema["paths"]

    assert schema["openapi"].startswith("3.")
    assert f"/api/v{settings.api_version}/health/live" in paths
    assert f"/api/v{settings.api_version}/health/ready" in paths

    # Business and operational routes are exposed under API v1.
    assert f"/api/v{settings.api_version}/login" in paths
    assert f"/api/v{settings.api_version}/user" in paths
    assert f"/api/v{settings.api_version}/role" in paths
    assert f"/api/v{settings.api_version}/permission" in paths
    assert f"/api/v{settings.api_version}/admin/init/create-first-user" in paths

    health = client.get(f"/api/v{settings.api_version}/health/live")
    assert health.status_code == 200
    assert health.json() == {"status": "alive"}


def test_versioned_root_endpoint_returns_expected_payload(client) -> None:
    response = client.get(f"/api/v{settings.api_version}/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello, World!"}


def test_unversioned_endpoints_are_not_available(client) -> None:
    assert client.get(f"/api/v{settings.api_version}").status_code == 200
    assert client.get(f"/api/v{settings.api_version}/health").status_code == 200


def test_service_error_handler_maps_known_codes() -> None:
    cases = {
        "not_found": status.HTTP_404_NOT_FOUND,
        "roles_not_found": status.HTTP_404_NOT_FOUND,
        "permissions_not_found": status.HTTP_404_NOT_FOUND,
        "invalid_credentials": status.HTTP_401_UNAUTHORIZED,
        "token_expired": status.HTTP_401_UNAUTHORIZED,
        "invalid_token": status.HTTP_401_UNAUTHORIZED,
        "forbidden": status.HTTP_403_FORBIDDEN,
        "account_locked": status.HTTP_423_LOCKED,
        "conflict": status.HTTP_409_CONFLICT,
        "integrity_error": status.HTTP_409_CONFLICT,
        "validation_error": status.HTTP_422_UNPROCESSABLE_CONTENT,
        "invalid_operation": status.HTTP_400_BAD_REQUEST,
        "service_error": status.HTTP_500_INTERNAL_SERVER_ERROR,
    }
    request = Request({"type": "http", "headers": []})

    for code, expected_status in cases.items():
        response = service_error_handler(
            request,
            ServiceError("test", code=code),
        )
        assert response.status_code == expected_status


def test_service_error_handler_fails_closed_for_unknown_code() -> None:
    request = Request({"type": "http", "headers": []})
    response = service_error_handler(
        request,
        ServiceError("unknown", code="unmapped_error"),
    )
    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
