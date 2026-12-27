from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import github_oauth, health, repos, reviews, webhooks
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="CodeGuard AI API",
    description="Autonomous AI Code Review & Security Platform (FastAPI + Ollama/Groq + Supabase)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Sliding-window per-IP rate limiter (120 req/min on /api/* except health & webhooks)
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_RATE_LIMIT = 120
_WINDOW_SEC = 60.0


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path not in {"/api/health", "/api/webhooks/github"}:
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        bucket = _RATE_BUCKETS[client_ip]
        while bucket and now - bucket[0] > _WINDOW_SEC:
            bucket.popleft()
        if len(bucket) >= _RATE_LIMIT:
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
        bucket.append(now)
    return await call_next(request)


app.include_router(health.router)
app.include_router(webhooks.router)
app.include_router(reviews.router)
app.include_router(repos.router)
app.include_router(github_oauth.router)
