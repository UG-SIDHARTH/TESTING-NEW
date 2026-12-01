"""Google AI / Gemini adapter for complementary reasoning and multimodal understanding."""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import Settings
from app.organs.base import BaseOrganAdapter, OrganExecutionError, OrganResult


class GeminiAdapter(BaseOrganAdapter):
    organ_name = "gemini"

    def __init__(
        self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._api_key = settings.gemini_api_key
        self._model = settings.gemini_model
        self._allow_mock = settings.allow_mock_providers
        self._transport = transport

    def is_live_configured(self) -> bool:
        return bool(self._api_key)

    async def execute(self, payload: dict[str, Any]) -> OrganResult:
        system_prompt = str(payload.get("system_prompt", ""))
        user_prompt = str(payload.get("user_prompt", ""))

        if self.is_live_configured():
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self._model}:generateContent"
            try:
                async with httpx.AsyncClient(timeout=25.0, transport=self._transport) as client:
                    resp = await client.post(
                        url,
                        headers={"x-goog-api-key": self._api_key},
                        json={
                            "systemInstruction": {"parts": [{"text": system_prompt}]},
                            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    return OrganResult(
                        organ=self.organ_name,
                        status="succeeded",
                        is_mock=False,
                        provider_label=f"live:gemini:{self._model}",
                        payload={"text": text},
                        raw_text=text,
                    )
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                if not self._allow_mock:
                    raise OrganExecutionError(f"Gemini request failed: {exc}") from exc

        if not self._allow_mock:
            raise OrganExecutionError("GEMINI_API_KEY missing and mocks disabled.")

        mock_text = (
            "[Mock Gemini Complementary Synthesis] Pedagogical framing ready for "
            f"'{user_prompt[:70]}'. Configure GEMINI_API_KEY in .env for live Gemini synthesis."
        )
        return OrganResult(
            organ=self.organ_name,
            status="succeeded",
            is_mock=True,
            provider_label="mock:gemini",
            payload={"text": mock_text},
            raw_text=json.dumps({"text": mock_text}),
        )
