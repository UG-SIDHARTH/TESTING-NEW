"""GPT-OSS adapter targeting any OpenAI-compatible GPU endpoint, with Gemini/mock fallback."""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import Settings
from app.organs.base import BaseOrganAdapter, OrganExecutionError, OrganResult


class GptOssAdapter(BaseOrganAdapter):
    organ_name = "gpt_oss"

    def __init__(
        self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._base_url = settings.gpt_oss_base_url.rstrip("/")
        self._api_key = settings.gpt_oss_api_key
        self._model = settings.gpt_oss_model
        self._allow_mock = settings.allow_mock_providers
        self._transport = transport

    def is_live_configured(self) -> bool:
        return bool(self._base_url and self._api_key)

    async def execute(self, payload: dict[str, Any]) -> OrganResult:
        system_prompt = str(payload.get("system_prompt", ""))
        user_prompt = str(payload.get("user_prompt", ""))
        subject = str(payload.get("subject", "engineering_science"))
        mode = str(payload.get("mode", "masterclass"))

        if self.is_live_configured():
            try:
                async with httpx.AsyncClient(timeout=30.0, transport=self._transport) as client:
                    resp = await client.post(
                        f"{self._base_url}/chat/completions",
                        headers={"Authorization": f"Bearer {self._api_key}"},
                        json={
                            "model": self._model,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                            "temperature": 0.2,
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                    return OrganResult(
                        organ=self.organ_name,
                        status="succeeded",
                        is_mock=False,
                        provider_label=f"live:gpt_oss:{self._model}",
                        payload={"text": content},
                        raw_text=content,
                    )
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                if not self._allow_mock:
                    raise OrganExecutionError(f"GPT-OSS request failed: {exc}") from exc

        if not self._allow_mock:
            raise OrganExecutionError(
                "GPT-OSS endpoint/key missing (set GPT_OSS_BASE_URL & GPT_OSS_API_KEY)."
            )

        explanation = (
            f"[Mock GPT-OSS Reasoning · {subject.replace('_', ' ')}] "
            f"Structured breakdown for mode '{mode}': identify conserved quantities, state "
            "assumptions, apply governing equations, and defer numerical answers to SciPy/C++."
        )
        return OrganResult(
            organ=self.organ_name,
            status="succeeded",
            is_mock=True,
            provider_label="mock:gpt_oss",
            payload={
                "text": explanation,
                "mock_note": "Set GPT_OSS_BASE_URL & GPT_OSS_API_KEY for live inference.",
            },
            raw_text=json.dumps({"text": explanation}),
        )
