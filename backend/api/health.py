"""Health check endpoint — verifies database connectivity."""

from fastapi import APIRouter

from backend.db.connection import check_connection

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check() -> dict:
    """Return service health including database connectivity."""
    db_ok = check_connection()
    return {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "error",
    }
