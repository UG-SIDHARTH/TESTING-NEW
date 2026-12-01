"""Phase 3 tests: 7 prompts, organ adapters, concurrency, retries, timeouts, and reconciliation."""

from __future__ import annotations

import asyncio
import json
import math
from typing import Any

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from app.brain import BrainOrchestrator, ConcurrencyLimits
from app.core.config import Settings
from app.main import create_app
from app.organs import (
    BaseOrganAdapter,
    GeminiAdapter,
    GptOssAdapter,
    OllamaAdapter,
    OrganResult,
    PerplexityAdapter,
    SciPyVerifierAdapter,
    reconcile_llm_and_scipy,
)
from app.prompts import (
    PromptValidationError,
    load_all_prompts,
    validate_prompt_json,
)


def test_all_seven_versioned_prompts_load_and_validate() -> None:
    prompts = load_all_prompts()
    assert len(prompts) == 7
    expected = {
        "01_master_brain_router",
        "02_diagnostic_interview_evaluator",
        "03_student_cognitive_profile_generator",
        "04_research_source_evaluator",
        "05_math_verification_agent",
        "06_visualization_planning_agent",
        "07_dual_channel_response_synthesizer",
    }
    assert set(prompts.keys()) == expected
    assert all(p.version == "1.0.0" for p in prompts.values())

    valid_route = validate_prompt_json(
        "01_master_brain_router",
        json.dumps(
            {
                "subject": "aerospace_engineering",
                "topic": "Hohmann Transfer",
                "complexity": "high",
                "requires_research": True,
                "requires_math_verification": True,
                "requires_cpp_kernel": False,
                "requires_visual_2d": True,
                "requires_sim_3d": True,
                "requires_manim": True,
                "suggested_organs": ["ollama", "gpt_oss", "scipy"],
                "routing_rationale": "Orbital transfer calculation with visualization.",
            }
        ),
    )
    assert valid_route.subject == "aerospace_engineering"  # type: ignore[attr-defined]

    with pytest.raises(PromptValidationError):
        validate_prompt_json("01_master_brain_router", '{"subject": "physics"}')


async def test_theory_mode_enforces_non_visual_routing() -> None:
    orchestrator = BrainOrchestrator(
        settings=Settings(
            _env_file=None,  # type: ignore[arg-type]
            allow_mock_providers=True,
            ollama_base_url="",
        )
    )
    plan, _, _ = await orchestrator.plan_request(
        request_id="req-theory",
        conversation_id="conv-theory",
        user_id="u-1",
        mode="theory",
        user_text="Explain orbital resonance conceptually.",
        visuals_enabled=True,
    )
    assert plan.strategy == "ASK"
    assert plan.requires_sim_3d is False
    assert plan.requires_manim is False


async def test_concurrent_execution_respects_semaphore_limit() -> None:
    total_active = 0
    total_peak = 0
    llm_active = 0
    llm_peak = 0

    class SlowParallelOrgan(BaseOrganAdapter):
        def __init__(self, name: str, is_llm: bool) -> None:
            self.organ_name = name
            self._is_llm = is_llm

        def is_live_configured(self) -> bool:
            return True

        async def execute(self, payload: dict[str, Any]) -> OrganResult:
            nonlocal total_active, total_peak, llm_active, llm_peak
            total_active += 1
            total_peak = max(total_peak, total_active)
            if self._is_llm:
                llm_active += 1
                llm_peak = max(llm_peak, llm_active)
            await asyncio.sleep(0.04)
            if self._is_llm:
                llm_active -= 1
            total_active -= 1
            return OrganResult(
                organ=self.organ_name,
                status="succeeded",
                is_mock=False,
                provider_label=f"test:{self.organ_name}",
                payload={"text": "ok"},
                raw_text="ok",
            )

    limits = ConcurrencyLimits(
        llm=asyncio.Semaphore(1),
        compute=asyncio.Semaphore(2),
        render=asyncio.Semaphore(1),
        io=asyncio.Semaphore(2),
    )
    settings = Settings(_env_file=None, allow_mock_providers=True, ollama_base_url="")  # type: ignore[arg-type]
    orchestrator = BrainOrchestrator(
        settings=settings,
        adapters={
            "ollama": OllamaAdapter(settings),
            "gpt_oss": SlowParallelOrgan("gpt_oss", is_llm=True),
            "gemini": SlowParallelOrgan("gemini", is_llm=True),
            "perplexity": SlowParallelOrgan("perplexity", is_llm=False),
            "scipy": SciPyVerifierAdapter(),
        },
        limits=limits,
    )

    plan, _, _ = await orchestrator.plan_request(
        request_id="req-conc",
        conversation_id="conv-conc",
        user_id="u-1",
        mode="masterclass",
        user_text="Research NASA orbital transfer history.",
    )
    results = await orchestrator.execute_plan(plan)
    assert results["t_reasoning"].status == "succeeded"
    assert results["t_gemini_comp"].status == "succeeded"
    assert results["t_research"].status == "succeeded"
    assert total_peak >= 2  # LLM and IO run concurrently via asyncio.gather
    assert llm_peak == 1  # llm semaphore(1) strictly bounds simultaneous LLM slots


async def test_retries_timeouts_and_graceful_degradation() -> None:
    flaky_attempts = 0

    class FlakyThenOkOrgan(BaseOrganAdapter):
        organ_name = "gpt_oss"

        def is_live_configured(self) -> bool:
            return True

        async def execute(self, payload: dict[str, Any]) -> OrganResult:
            nonlocal flaky_attempts
            flaky_attempts += 1
            if flaky_attempts == 1:
                raise RuntimeError("Transient 503 error")
            return OrganResult(
                organ="gpt_oss",
                status="succeeded",
                is_mock=False,
                provider_label="test:recovered",
                payload={"text": "Recovered after retry."},
                raw_text="Recovered after retry.",
            )

    class AlwaysTimeoutOrgan(BaseOrganAdapter):
        organ_name = "gemini"

        def is_live_configured(self) -> bool:
            return True

        async def execute(self, payload: dict[str, Any]) -> OrganResult:
            await asyncio.sleep(0.5)
            return OrganResult(
                organ="gemini",
                status="succeeded",
                is_mock=False,
                provider_label="test:never",
            )

    settings = Settings(_env_file=None, allow_mock_providers=True, ollama_base_url="")  # type: ignore[arg-type]
    orchestrator = BrainOrchestrator(
        settings=settings,
        adapters={
            "ollama": OllamaAdapter(settings),
            "gpt_oss": FlakyThenOkOrgan(),
            "gemini": AlwaysTimeoutOrgan(),
            "perplexity": PerplexityAdapter(settings),
            "scipy": SciPyVerifierAdapter(),
        },
    )
    plan, _, _ = await orchestrator.plan_request(
        request_id="req-retry",
        conversation_id="conv-retry",
        user_id="u-1",
        mode="direct",
        user_text="Explain escape velocity.",
    )
    # Shorten gemini timeout explicitly to exercise timeout fast
    for task in plan.tasks:
        if task.task_id == "t_gemini_comp":
            task.timeout_ms = 100
            task.max_retries = 0

    results = await orchestrator.execute_plan(plan)
    assert flaky_attempts == 2
    assert results["t_reasoning"].status == "succeeded"
    assert results["t_reasoning"].attempts == 2
    assert results["t_gemini_comp"].status == "timed_out"


async def test_llm_vs_scipy_conflict_reconciliation() -> None:
    # 1. Unit-aware agreement: 11.186 km/s matches ~11185.97 m/s within tolerance
    agree = reconcile_llm_and_scipy(
        scipy_value=11185.97,
        scipy_unit="m/s",
        llm_value=11.186,
        llm_unit="km/s",
    )
    assert agree.reconciled is False

    # 2. Wrong LLM numerical result is overridden inside full BrainOrchestrator run
    settings = Settings(_env_file=None, allow_mock_providers=True, ollama_base_url="")  # type: ignore[arg-type]
    orchestrator = BrainOrchestrator(settings=settings)
    response = await orchestrator.run_turn(
        conversation_id="conv-rec",
        user_id="u-1",
        mode="quick",
        user_text="Calculate Earth escape velocity.",
        llm_proposed_value=5000.0,
        llm_proposed_unit="m/s",
    )
    assert response.metadata.verification_status == "scipy_verified"
    assert response.metadata.disagreement_reconciled is True
    assert any(
        "overridden by SciPy verified" in note for note in response.metadata.reconciliation_notes
    )
    calc_blocks = [b for b in response.visual_workspace.blocks if b.type == "calculation_result"]
    assert len(calc_blocks) == 1
    assert math.isclose(float(calc_blocks[0].content["value"]), 11185.97, rel_tol=1e-3)


async def test_http_adapters_with_mock_transport_and_status_endpoint() -> None:
    def _mock_handler(request: httpx.Request) -> httpx.Response:
        if "generativelanguage.googleapis.com" in str(request.url):
            assert request.headers.get("x-goog-api-key") == "test-gemini-key"
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "Gemini HTTP ok"}]}}]},
            )
        if "api.perplexity.ai" in str(request.url):
            assert request.headers.get("authorization") == "Bearer test-pplx-key"
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": "Perplexity HTTP ok"}}],
                    "citations": ["https://science.nasa.gov/"],
                },
            )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "GPT-OSS HTTP ok"}}]},
        )

    transport = httpx.MockTransport(_mock_handler)
    settings = Settings(
        _env_file=None,  # type: ignore[arg-type]
        gpt_oss_base_url="https://gpu.example.com/v1",
        gpt_oss_api_key="test-gpt-key",
        perplexity_api_key="test-pplx-key",
        gemini_api_key="test-gemini-key",
        allow_mock_providers=False,
    )
    g_res = await GeminiAdapter(settings, transport=transport).execute({"user_prompt": "hi"})
    p_res = await PerplexityAdapter(settings, transport=transport).execute({"user_prompt": "hi"})
    o_res = await GptOssAdapter(settings, transport=transport).execute({"user_prompt": "hi"})
    assert g_res.is_mock is False and g_res.raw_text == "Gemini HTTP ok"
    assert p_res.is_mock is False and len(p_res.payload["citations"]) == 1
    assert o_res.is_mock is False and o_res.raw_text == "GPT-OSS HTTP ok"

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        st = await client.get("/api/v1/brain/status")
        assert st.status_code == 200
        body = st.json()
        assert len(body["prompts"]) == 7
        assert body["adapters"]["scipy"]["live_configured"] is True
