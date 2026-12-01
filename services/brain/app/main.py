"""FastAPI application entrypoint for APOLLON Brain."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.assets import router as assets_router
from app.api.auth import router as auth_router
from app.api.brain import router as brain_router
from app.api.chat import router as chat_router
from app.api.conversations import router as conversations_router
from app.api.education import router as education_router
from app.api.health import router as health_router
from app.api.share import router as share_router
from app.api.simulations import router as simulations_router
from app.api.social import router as social_router
from app.api.voice import router as voice_router
from app.core.config import get_settings
from app.core.logging_security import install_secure_logging
from app.core.rate_limit import get_rate_limiter

_logger = logging.getLogger("apollon.brain")


def _rate_bucket_and_limit(path: str) -> tuple[str, int] | None:
    settings = get_settings()
    if path.startswith("/api/v1/health"):
        return None
    if path.startswith("/api/v1/auth/login") or path.startswith("/api/v1/auth/register"):
        return "auth", settings.rate_limit_auth_per_min
    if path.startswith("/api/v1/assets/upload") or path.startswith("/api/v1/voice/transcribe"):
        return "upload", settings.rate_limit_upload_per_min
    if path.startswith("/api/v1/"):
        return "api", settings.rate_limit_api_per_min
    return None


def create_app() -> FastAPI:
    install_secure_logging()
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description="APOLLON central Python orchestrator, educational engine, and social API.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def security_and_rate_limit_middleware(request: Request, call_next):
        if request.method != "OPTIONS":
            cur_settings = get_settings()
            if cur_settings.rate_limit_enabled:
                rule = _rate_bucket_and_limit(request.url.path)
                if rule is not None:
                    bucket, limit = rule
                    client_ip = request.headers.get("x-forwarded-for", "").split(",")[
                        0
                    ].strip() or (request.client.host if request.client else "unknown")
                    verdict = get_rate_limiter().check(bucket, client_ip, limit)
                    if not verdict.allowed:
                        return JSONResponse(
                            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                            content={
                                "detail": "Too many requests. Please slow down and try again."
                            },
                            headers={
                                "Retry-After": str(verdict.retry_after_sec),
                                "X-RateLimit-Limit": str(verdict.limit),
                                "X-RateLimit-Remaining": "0",
                                "X-Content-Type-Options": "nosniff",
                                "X-Frame-Options": "DENY",
                            },
                        )

        try:
            response = await call_next(request)
        except Exception:
            _logger.exception(
                "Unhandled error while processing %s %s", request.method, request.url.path
            )
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Internal server error."},
                headers={
                    "X-Content-Type-Options": "nosniff",
                    "X-Frame-Options": "DENY",
                    "Referrer-Policy": "no-referrer",
                },
            )

        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(brain_router)
    app.include_router(conversations_router)
    app.include_router(assets_router)
    app.include_router(chat_router)
    app.include_router(education_router)
    app.include_router(simulations_router)
    app.include_router(voice_router)
    app.include_router(social_router)
    app.include_router(share_router)
    return app


app = create_app()
