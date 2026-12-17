"""TestForge FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core import database
from app.core.config import get_settings
from app.core.rate_limit import RateLimitMiddleware
from app.core.security_headers import RequestCorrelationMiddleware, SecurityHeadersMiddleware
from app.services.auth_service import ensure_roles_and_permissions

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_directories()
    database.init_db()
    db = database.SessionLocal()
    try:
        ensure_roles_and_permissions(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="TestForge – AI-Assisted Software Testing Platform",
    description=(
        "Enterprise software testing and quality management platform with local AI test generation, "
        "automated Pytest/Selenium/Playwright/HTTPX execution, coverage.py analysis, bug tracking, "
        "and executive analytics."
    ),
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    RateLimitMiddleware,
    max_requests=settings.RATE_LIMIT_REQUESTS,
    window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestCorrelationMiddleware)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc) if settings.DEBUG else "Unexpected error"},
    )


@app.get("/health", tags=["System"])
@app.get("/api/v1/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
    }


app.include_router(api_router, prefix="/api/v1")
