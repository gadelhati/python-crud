# app/routers/api.py
# This file defines the API router and includes all sub-routers for the application.

from fastapi import APIRouter

from app.config import settings
from app.routers.admin import admin
from app.routers.auth import auth
from app.routers.base import base
from app.routers.item import item
from app.routers.permission import permission
from app.routers.registration import registration
from app.routers.role import role
from app.routers.user import user

api = APIRouter(prefix=f"/api/v{settings.api_version}")

api.include_router(base)
api.include_router(admin)
api.include_router(auth)
api.include_router(registration)
api.include_router(user)
api.include_router(role)
api.include_router(permission)
api.include_router(item)
