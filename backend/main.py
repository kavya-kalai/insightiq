"""InsightIQ FastAPI Main Application Entrypoint."""

from __future__ import annotations
import time
from collections import defaultdict
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.config import settings
from backend.routers import analyst, auth, cleaning, compliance, datasets, eda, health, profiling, projects

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Autonomous Data Intelligence & Decision Support Platform API",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ------------------------------------------
# 1. CORS Middleware (Configurable via ENV)
# ------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------
# 2. Simple In-Memory Rate Limiting Middleware
# ------------------------------------------
client_request_counts: dict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def rate_limiting_middleware(request: Request, call_next):
    # Bypass rate limiting for docs, openapi, and health check
    path = request.url.path
    if path in {"/health", "/docs", "/openapi.json", "/redoc"}:
        return await call_next(request)

    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window_start = now - 60.0

    # Prune timestamps older than 60 seconds
    timestamps = [t for t in client_request_counts[client_ip] if t > window_start]
    timestamps.append(now)
    client_request_counts[client_ip] = timestamps

    if len(timestamps) > settings.RATE_LIMIT_PER_MINUTE:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "detail": f"Rate limit exceeded: maximum {settings.RATE_LIMIT_PER_MINUTE} requests per minute.",
                "error_type": "RateLimitExceeded",
            },
        )

    return await call_next(request)


# ------------------------------------------
# 3. Global Exception Handler
# ------------------------------------------
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Ensure consistent error responses across all endpoints."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": f"Internal Server Error: {str(exc)}",
            "error_type": exc.__class__.__name__,
        },
    )


# ------------------------------------------
# 4. Include Routers
# ------------------------------------------
app.include_router(health.router)
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(datasets.router, prefix=settings.API_PREFIX)
app.include_router(profiling.router, prefix=settings.API_PREFIX)
app.include_router(cleaning.router, prefix=settings.API_PREFIX)
app.include_router(eda.router, prefix=settings.API_PREFIX)
app.include_router(analyst.router, prefix=settings.API_PREFIX)
app.include_router(projects.router, prefix=settings.API_PREFIX)
app.include_router(compliance.router, prefix=settings.API_PREFIX)



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
