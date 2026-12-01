"""Voice speech-to-text endpoint with honest fallback reporting."""

from __future__ import annotations

import base64
from typing import Annotated

import httpx
from apollon_schemas import SpeechToTextResponse
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.config import Settings, get_settings

router = APIRouter(prefix="/api/v1/voice", tags=["voice"])
SettingsDep = Annotated[Settings, Depends(get_settings)]

MAX_AUDIO_BYTES = 15 * 1024 * 1024


@router.post("/transcribe", response_model=SpeechToTextResponse)
async def transcribe_voice_audio(
    file: Annotated[UploadFile, File(...)],
    settings: SettingsDep,
) -> SpeechToTextResponse:
    """Transcribe uploaded voice audio via Gemini if configured; never fabricate transcripts."""
    audio_bytes = await file.read(MAX_AUDIO_BYTES + 1)
    if not audio_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio file is empty.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Audio exceeds 15 MB limit.",
        )

    mime = (file.content_type or "audio/webm").split(";")[0].strip().lower()
    if settings.gemini_api_key:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent"
        )
        b64 = base64.b64encode(audio_bytes).decode("ascii")
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    url,
                    headers={"x-goog-api-key": settings.gemini_api_key},
                    json={
                        "contents": [
                            {
                                "role": "user",
                                "parts": [
                                    {"text": "Transcribe this student audio verbatim."},
                                    {"inlineData": {"mimeType": mime, "data": b64}},
                                ],
                            }
                        ]
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                transcript = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                return SpeechToTextResponse(
                    transcript=transcript,
                    is_mock=False,
                    provider_label=f"live:gemini:{settings.gemini_model}",
                    duration_ms=0,
                    note=None,
                )
        except Exception as exc:
            return SpeechToTextResponse(
                transcript="",
                is_mock=True,
                provider_label="error:gemini_stt",
                duration_ms=0,
                note=f"Live audio transcription failed ({exc}); use text input instead.",
            )

    return SpeechToTextResponse(
        transcript="",
        is_mock=True,
        provider_label="mock:stt_unconfigured",
        duration_ms=0,
        note=(
            "Configure GEMINI_API_KEY in .env for server-side audio transcription, "
            "or use browser SpeechRecognition / text input."
        ),
    )
