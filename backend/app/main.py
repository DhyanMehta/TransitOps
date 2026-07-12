from __future__ import annotations

import logging
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import DatabaseConfigurationError, register_exception_handlers
from app.core.logging import configure_logging
from app.db.init_db import init_db
from app.db.session import dispose_engine, get_engine
from app.routers.auth import router as auth_router
from app.routers.health import router as health_router


configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS or ["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    started_at = perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "request_error",
            extra={
                "method": request.method,
                "path": request.url.path,
            },
        )
        raise

    duration_ms = round((perf_counter() - started_at) * 1000, 2)
    logger.info(
        "request_complete",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
            "client_host": request.client.host if request.client else None,
        },
    )
    return response


register_exception_handlers(app)
app.include_router(health_router)
app.include_router(auth_router)


@app.on_event("startup")
async def on_startup() -> None:
    logger.info("application_startup", extra={"environment": settings.ENVIRONMENT})
    try:
        engine = get_engine()
    except DatabaseConfigurationError:
        logger.warning(
            "database_not_configured",
            extra={"detail": "DATABASE_URL is missing. Skipping table initialization."},
        )
        return

    await init_db(engine)


@app.on_event("shutdown")
async def on_shutdown() -> None:
    await dispose_engine()
    logger.info("application_shutdown")
