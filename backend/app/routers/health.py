from __future__ import annotations

from fastapi import APIRouter

from app.db.session import ping_database


router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict[str, object]:
    await ping_database()
    return {
        "status": "ok",
        "database": {
            "status": "ok",
            "detail": "Application and database are healthy.",
        },
    }
