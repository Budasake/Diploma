"""
FastAPI application entry point.

Run in development (from the backend folder):
    uv run fastapi dev app/main.py
Interactive API docs: http://localhost:8000/docs
"""

import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ai import drafts as ai_drafts
from app.ai import embeddings
from app.api import (
    admin,
    analytics,
    auth,
    calendar,
    chat,
    courses,
    drafts,
    faq,
    health,
    labs,
    learning,
    materials,
    organizations,
    search,
    topics,
)
from app.core.config import get_settings
from app.ingest.pipeline import fail_interrupted_jobs

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Background jobs don't survive a restart; mark unfinished ones as failed.
    fail_interrupted_jobs()
    ai_drafts.fail_interrupted_jobs()
    # Load the embedding model now (a few seconds) instead of during the first question.
    threading.Thread(target=embeddings.get_model, daemon=True).start()
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def check_origin(request: Request, call_next):
    """CSRF guard when the login cookie is SameSite=None.

    The browser then sends the cookie even with a form that another site posts to us
    (a plain form post needs no CORS permission), so a request that changes data must
    come from one of our own sites. Browsers always add the Origin header to such
    requests; apps and scripts without one (Android / iOS, curl) are not browsers and
    can't be tricked this way, so they pass.
    """
    s = get_settings()
    if s.auth_cookie_samesite == "none" and request.method in _UNSAFE_METHODS:
        origin = request.headers.get("origin")
        if origin is not None and origin.rstrip("/") not in s.allowed_origins:
            return JSONResponse({"detail": "forbidden_origin"}, status_code=403)
    return await call_next(request)


# Let the Next.js frontend (and EXTRA_ORIGINS, e.g. the Flutter web app) call this API
# from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Every endpoint lives under /api (e.g. /api/health).
app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(courses.router, prefix="/api")
app.include_router(materials.router, prefix="/api")
app.include_router(faq.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(drafts.router, prefix="/api")
app.include_router(topics.router, prefix="/api")
app.include_router(learning.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(calendar.router, prefix="/api")
app.include_router(labs.router, prefix="/api")
app.include_router(organizations.router, prefix="/api")
