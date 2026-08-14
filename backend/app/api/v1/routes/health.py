"""Endpointuri de sanatate.

- /health       -> liveness: raspunde fara sa atinga dependentele externe.
- /health/ready -> readiness: verifica baza de date si extensia PostGIS.
"""

from typing import Any

from fastapi import APIRouter, Response, status
from sqlalchemy import text

from app.api.deps import SessionDep
from app.core.config import settings
from app.core.logging import get_logger

router = APIRouter()
log = get_logger(__name__)

POSTGIS_VERSION_SQL = text("SELECT extversion FROM pg_extension WHERE extname = 'postgis'")


@router.get("/health", summary="Liveness probe")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "env": settings.ENV,
    }


@router.get("/health/ready", summary="Readiness probe")
async def readiness(response: Response, session: SessionDep) -> dict[str, Any]:
    checks: dict[str, Any] = {"database": "down", "postgis": "missing"}

    try:
        await session.execute(text("SELECT 1"))
        checks["database"] = "up"
        result = await session.execute(POSTGIS_VERSION_SQL)
        version = result.scalar_one_or_none()
        if version:
            checks["postgis"] = version
    except Exception as exc:  # pragma: no cover - depinde de infrastructura
        log.warning("readiness_check_failed", error=str(exc))

    ready = checks["database"] == "up" and checks["postgis"] != "missing"
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {"status": "ready" if ready else "not_ready", "checks": checks}
