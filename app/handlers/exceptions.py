"""Centralized exception handlers for the API."""

import logging
from http import HTTPStatus

from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.base import FieldError, ResponseError
from app.services.base import ServiceError

logger = logging.getLogger(__name__)


STATUS_BY_ERROR_CODE: dict[str, int] = {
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


def _error_response(
    http_status: int,
    message: str,
    *,
    error_code: str | None = None,
    validation_errors: list[FieldError] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Builds the standard API error response."""

    response = ResponseError(
        code=http_status,
        status=HTTPStatus(http_status).phrase,
        message=message,
        error_code=error_code,
        validation_errors=validation_errors,
    )

    return JSONResponse(
        status_code=http_status,
        content=response.model_dump(exclude_none=True),
        headers=headers,
    )


def service_error_handler(
    _: Request,
    exc: ServiceError,
) -> JSONResponse:
    """Handles application service errors."""

    http_status = STATUS_BY_ERROR_CODE.get(
        exc.code,
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )

    headers = (
        {"WWW-Authenticate": "Bearer"} if http_status == status.HTTP_401_UNAUTHORIZED else None
    )

    return _error_response(
        http_status,
        exc.message,
        error_code=exc.code,
        headers=headers,
    )


def http_exception_handler(
    _: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    """Handles HTTP exceptions raised by routes and dependencies."""

    message = (
        exc.detail if isinstance(exc.detail, str) else "A solicitação não pôde ser processada."
    )

    return _error_response(
        exc.status_code,
        message,
        headers=exc.headers,
    )


def validation_exception_handler(
    _: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handles request validation errors without exposing rejected values."""

    validation_errors = [
        FieldError(
            field=".".join(str(part) for part in error.get("loc", ())),
            message=error["msg"],
        )
        for error in exc.errors()
    ]

    return _error_response(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "A validação da requisição falhou.",
        error_code="validation_error",
        validation_errors=validation_errors,
    )


def rate_limit_exception_handler(
    _: Request,
    exc: RateLimitExceeded,
) -> JSONResponse:
    """Handles rate limit violations."""

    return _error_response(
        status.HTTP_429_TOO_MANY_REQUESTS,
        "Limite de requisições excedido.",
        error_code="rate_limit_exceeded",
    )


def unhandled_exception_handler(
    _: Request,
    exc: Exception,
) -> JSONResponse:
    """Handles unexpected exceptions without exposing internal details."""

    logger.exception(
        "Unhandled application exception.",
        exc_info=exc,
    )

    return _error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "Erro interno do servidor.",
        error_code="internal_server_error",
    )


def register_exception_handlers(app) -> None:
    """Registers all application exception handlers."""

    app.add_exception_handler(ServiceError, service_error_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RateLimitExceeded, rate_limit_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
