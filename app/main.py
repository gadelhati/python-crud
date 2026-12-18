# app/main.py - Main application entry point for FastAPI, including
# router registration and application lifespan management
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import SessionLocal
from app.handlers.exceptions import register_exception_handlers
from app.rate_limit import limiter
from app.routers.api import api
from app.services.auth import ServiceAuth
from app.services.permission import ServicePermission
from app.services.role import ServiceRole

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    """Manages application startup and shutdown."""

    # Tables are created through: alembic upgrade head

    with SessionLocal() as db:
        try:
            ServicePermission(db).sync_with_enum()
            ServiceRole(db).sync_hierarchy()
            ServiceAuth(db).purge_expired_tokens()
            db.commit()

            logger.info("Permissions synchronized with EnumPermissionAction.")

        except Exception:
            db.rollback()
            logger.exception("Failed to synchronize permissions on startup.")
            raise

    yield


app = FastAPI(
    title="Python Crud",
    lifespan=lifespan,
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url="/redoc" if settings.enable_docs else None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)

app.state.limiter = limiter

app.include_router(api)


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        root_path=settings.root_path,
        reload=settings.reload,
    )
