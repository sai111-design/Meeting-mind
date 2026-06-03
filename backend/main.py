"""FastAPI app entry point — configures CORS, mounts routes, and starts the server."""

import asyncio
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.health import router as health_router
from backend.api.meetings import router as meetings_router
from backend.api.transcripts import router as transcripts_router
from backend.api.websocket import router as ws_router
from backend.core.config import CORS_ORIGIN
from backend.core.event_bus import set_loop
from backend.db.connection import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
log = logging.getLogger(__name__)

app = FastAPI(
    title="MeetingMind API",
    description="AI-powered meeting transcription and insight extraction",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[CORS_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(meetings_router)
app.include_router(transcripts_router)
app.include_router(ws_router)


@app.on_event("startup")
async def on_startup() -> None:
    """Initialize database schema and bind the event bus to the running event loop."""
    log.info("Running database migration on startup")
    init_db()
    set_loop(asyncio.get_running_loop())
    log.info("Startup complete")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch unhandled exceptions and return structured JSON — never raw tracebacks."""
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
