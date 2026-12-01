"""FastAPI application entrypoint for APOLLON Brain."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


def create_app() -> FastAPI:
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
