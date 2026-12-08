"""Local custom dashboard and awake-session runner on one FastAPI process."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import logging
from pathlib import Path
import platform
import sys

from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .api import app, service
from .config import ROOT
from .session_worker import tick
from .read_connectors import router as read_connector_router


async def _session_loop() -> None:
    while True:
        try:
            if platform.system() == "Darwin":
                await asyncio.to_thread(tick, service)
        except Exception:
            # Provider errors may contain message content. Do not log exceptions.
            logging.getLogger(__name__).warning("Work Session tick failed; next tick will recheck persisted state")
        await asyncio.sleep(5)


previous_lifespan = app.router.lifespan_context


@asynccontextmanager
async def lifespan(application):
    async with previous_lifespan(application):
        task = asyncio.create_task(_session_loop())
        application.state.scheduler_running = True
        try:
            yield
        finally:
            application.state.scheduler_running = False
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass


app.router.lifespan_context = lifespan
app.include_router(read_connector_router)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]", "testserver"])


@app.middleware("http")
async def browser_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    if not request.url.path.startswith(("/docs", "/redoc")):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        )
    response.headers["Cache-Control"] = "no-store"
    return response


frontend = ROOT / "frontend"
if not frontend.is_dir():
    frontend = Path(sys.prefix) / "share" / "careerpilot" / "frontend"
if frontend.is_dir():
    app.mount("/", StaticFiles(directory=frontend, html=True), name="dashboard")
