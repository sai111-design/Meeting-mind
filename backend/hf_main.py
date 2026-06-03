"""FastAPI entrypoint used by the Hugging Face Spaces single-container build.

Wraps `backend.main:app` and mounts the pre-built Vite SPA at `/`, so one
process serves both the REST/WebSocket API and the static frontend at
`http://<space>/`.

Local development uses `backend.main:app` directly via uvicorn — this module
is only loaded inside the HF Spaces image.
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.main import app as api_app

log = logging.getLogger(__name__)

# The HF Spaces Dockerfile copies the built SPA here.
FRONTEND_DIST = Path("/app/frontend_dist")

app: FastAPI = api_app

if FRONTEND_DIST.exists():
    # Serve all built assets (JS/CSS/etc.) under their hashed paths.
    app.mount(
        "/assets",
        StaticFiles(directory=str(FRONTEND_DIST / "assets")),
        name="frontend-assets",
    )

    @app.get("/", include_in_schema=False)
    async def _spa_root() -> FileResponse:
        return FileResponse(str(FRONTEND_DIST / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    async def _spa_fallback(full_path: str) -> FileResponse:
        """SPA history-API fallback.

        Returns index.html for any path that's not the API, an /assets file,
        or a websocket route — letting the React router resolve the URL
        client-side. The catch-all is intentionally LAST so explicit routes
        always win.
        """
        candidate = FRONTEND_DIST / full_path
        if candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
else:
    log.warning("Frontend dist not found at %s — API-only mode", FRONTEND_DIST)
