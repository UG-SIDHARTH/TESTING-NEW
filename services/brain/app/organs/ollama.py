"""Ollama adapter for fast classification, Socratic diagnostics, and lightweight routing."""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import Settings
from app.organs.base import BaseOrganAdapter, OrganExecutionError, OrganResult


class OllamaAdapter(BaseOrganAdapter):
    organ_name = "ollama"

    def __init__(
        self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._base_url = settings.ollama_base_url.rstrip("/")
        self._model = settings.ollama_model
        self._allow_mock = settings.allow_mock_providers
        self._transport = transport

    def is_live_configured(self) -> bool:
        return bool(self._base_url)

    async def probe_live(self) -> bool:
        if not self._base_url:
            return False
        try:
            async with httpx.AsyncClient(timeout=2.0, transport=self._transport) as client:
                resp = await client.get(f"{self._base_url}/api/tags")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False

    async def execute(self, payload: dict[str, Any]) -> OrganResult:
        system_prompt = str(payload.get("system_prompt", ""))
        user_prompt = str(payload.get("user_prompt", ""))
        mode = str(payload.get("mode", "masterclass"))

        if self._base_url:
            try:
                async with httpx.AsyncClient(timeout=12.0, transport=self._transport) as client:
                    resp = await client.post(
                        f"{self._base_url}/api/chat",
                        json={
                            "model": self._model,
                            "stream": False,
                            "format": "json" if payload.get("expect_json") else None,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    content = data.get("message", {}).get("content", "")
                    parsed = json.loads(content) if payload.get("expect_json") else {}
                    return OrganResult(
                        organ=self.organ_name,
                        status="succeeded",
                        is_mock=False,
                        provider_label=f"live:ollama:{self._model}",
                        payload=parsed if isinstance(parsed, dict) else {"raw": parsed},
                        raw_text=content,
                    )
            except (httpx.HTTPError, json.JSONDecodeError, ValueError) as exc:
                if not self._allow_mock:
                    raise OrganExecutionError(f"Ollama unavailable: {exc}") from exc

        if not self._allow_mock:
            raise OrganExecutionError("Ollama is not configured and mock providers are disabled.")

        # Clearly labelled deterministic local mock fallback
        mock_payload = _mock_ollama_classify(user_prompt, mode)
        return OrganResult(
            organ=self.organ_name,
            status="succeeded",
            is_mock=True,
            provider_label="mock:ollama",
            payload=mock_payload,
            raw_text=json.dumps(mock_payload),
        )


def _mock_ollama_classify(prompt: str, mode: str) -> dict[str, Any]:
    lowered = prompt.lower()
    is_orbital = any(
        k in lowered for k in ("orbit", "hohmann", "kepler", "escape velocity", "rocket")
    )
    is_projectile = any(
        k in lowered for k in ("projectile", "trajectory", "launch angle", "ballistic")
    )
    is_integral = any(k in lowered for k in ("integrate", "integral", "area under"))
    is_history_bio = any(
        k in lowered for k in ("history", "treaty", "biology", "philosophy", "economics")
    )

    if is_orbital:
        subject, topic, complexity = "aerospace_engineering", "Orbital Mechanics", "high"
    elif is_projectile:
        subject, topic, complexity = "classical_mechanics", "Projectile Kinematics", "medium"
    elif is_integral:
        subject, topic, complexity = "applied_mathematics", "Definite Integration", "medium"
    elif is_history_bio:
        subject, topic, complexity = "conceptual_sciences", "Theoretical Foundations", "medium"
    else:
        subject, topic, complexity = "engineering_science", "Core Scientific Principles", "medium"

    has_math = (
        is_orbital
        or is_projectile
        or is_integral
        or any(
            k in lowered
            for k in ("calculate", "compute", "solve", "derive", "equation", "velocity", "delta-v")
        )
    )
    non_visual = mode == "theory" or is_history_bio
    return {
        "subject": subject,
        "topic": topic,
        "complexity": complexity,
        "requires_research": is_orbital
        or is_history_bio
        or "research" in lowered
        or "nasa" in lowered,
        "requires_math_verification": has_math,
        "requires_cpp_kernel": is_orbital and "propagate" in lowered,
        "requires_visual_2d": not non_visual and mode != "quick",
        "requires_sim_3d": (is_orbital or is_projectile) and mode not in ("theory", "quick"),
        "requires_manim": has_math and mode in ("masterclass", "direct"),
        "suggested_organs": [
            o
            for o in (
                "ollama",
                "gpt_oss",
                "perplexity" if (is_orbital or is_history_bio) else None,
                "scipy" if has_math else None,
            )
            if o is not None
        ],
        "routing_rationale": f"Classified '{topic}' under mode '{mode}' (mock:ollama fallback).",
    }
