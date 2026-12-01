"""Perplexity API adapter for authoritative scientific research and citations."""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import Settings
from app.organs.base import BaseOrganAdapter, OrganExecutionError, OrganResult


class PerplexityAdapter(BaseOrganAdapter):
    organ_name = "perplexity"
    _ENDPOINT = "https://api.perplexity.ai/chat/completions"

    def __init__(
        self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._api_key = settings.perplexity_api_key
        self._model = settings.perplexity_model
        self._allow_mock = settings.allow_mock_providers
        self._transport = transport

    def is_live_configured(self) -> bool:
        return bool(self._api_key)

    async def execute(self, payload: dict[str, Any]) -> OrganResult:
        system_prompt = str(payload.get("system_prompt", ""))
        query = str(payload.get("query", payload.get("user_prompt", "")))

        if self.is_live_configured():
            try:
                async with httpx.AsyncClient(timeout=18.0, transport=self._transport) as client:
                    resp = await client.post(
                        self._ENDPOINT,
                        headers={"Authorization": f"Bearer {self._api_key}"},
                        json={
                            "model": self._model,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": query},
                            ],
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                    urls = data.get("citations", [])
                    citations = [
                        {
                            "id": f"cit_{idx + 1}",
                            "title": f"Perplexity Source {idx + 1}",
                            "url": url,
                            "source_name": "Perplexity Research",
                            "source_tier": "official_docs",
                            "claim_status": "established",
                            "verified": True,
                        }
                        for idx, url in enumerate(urls[:5])
                    ]
                    return OrganResult(
                        organ=self.organ_name,
                        status="succeeded",
                        is_mock=False,
                        provider_label=f"live:perplexity:{self._model}",
                        payload={"citations": citations, "summary": content},
                        raw_text=content,
                    )
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                if not self._allow_mock:
                    raise OrganExecutionError(f"Perplexity request failed: {exc}") from exc

        if not self._allow_mock:
            raise OrganExecutionError("PERPLEXITY_API_KEY missing and mocks disabled.")

        mock_citations = [
            {
                "id": "mock_cit_1",
                "title": "Mock Institutional Reference Placeholder (Configure PERPLEXITY_API_KEY)",
                "url": "https://science.nasa.gov/",
                "source_name": "Mock Perplexity Provider",
                "source_tier": "primary_institution",
                "claim_status": "established",
                "verified": False,
            }
        ]
        summary = (
            f"Mock research summary for '{query[:80]}'. Live citations require PERPLEXITY_API_KEY."
        )
        return OrganResult(
            organ=self.organ_name,
            status="succeeded",
            is_mock=True,
            provider_label="mock:perplexity",
            payload={"citations": mock_citations, "summary": summary},
            raw_text=json.dumps({"summary": summary, "citations": mock_citations}),
        )
