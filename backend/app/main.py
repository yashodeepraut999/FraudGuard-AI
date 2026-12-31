import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes import api, public
from backend.app.core.config import ORIGINS
from backend.app.database.session import initialize


@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


app = FastAPI(title="FraudGuard AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Authorization", "Content-Type"],
)
log = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def audit(request: Request, call_next):
    start = time.monotonic()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("Unhandled request error")
        return JSONResponse({"detail": "Service unavailable"}, status_code=500)
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        log.info(
            "%s %s %s %.3fs",
            request.method,
            getattr(request.scope.get("route"), "path", "unknown"),
            response.status_code,
            time.monotonic() - start,
        )
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {"detail": "; ".join(f"{e['loc'][-1]} — {e['msg']}" for e in exc.errors())}, 422
    )


app.include_router(public)
app.include_router(api)
if Path("frontend/dist/index.html").exists():
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="console")
