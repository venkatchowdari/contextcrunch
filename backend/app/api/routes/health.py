"""
app/api/routes/health.py
─────────────────────────
GET /api/health — liveness probe.
GET /api/health/ready — readiness probe (checks Redis connection).
"""

from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from loguru import logger

from app.core.config import get_settings

router = APIRouter()
settings = get_settings()


@router.get("/health", summary="Liveness probe")
async def health_live():
    return {"status": "ok", "service": settings.APP_NAME}


@router.get("/health/ready", summary="Readiness probe (checks Redis)")
async def health_ready():
    """Returns 200 if Redis is reachable, 503 otherwise."""
    try:
        import redis
        r = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        r.ping()
        redis_ok = True
    except Exception as exc:
        logger.warning(f"Redis not reachable: {exc}")
        redis_ok = False

    payload = {
        "status": "ready" if redis_ok else "degraded",
        "redis": "ok" if redis_ok else "unavailable",
        "note": "App runs in sync-only mode when Redis is unavailable.",
    }
    code = status.HTTP_200_OK if redis_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(content=payload, status_code=code)
