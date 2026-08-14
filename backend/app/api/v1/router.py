"""Agregatorul de rute pentru API v1."""

from fastapi import APIRouter

from app.api.v1.routes import health

api_router = APIRouter()
api_router.include_router(health.router, tags=["system"])

# Etapa 3+: auth, farms, fields, sensors, satellite, recommendations
