"""Central Python Brain orchestrator: routing, concurrent DAG, retries, and reconciliation."""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from apollon_schemas import (
    MODE_STRATEGY_MAP,
    AssessmentQuestion,
    AttachmentMetadata,
    Citation,
    CognitiveProfile,
    DiagnosticStateSummary,
    DualChannelMetadata,
    DualChannelResponse,
    InterruptContext,
    LearningMode,
    OrchestrationPlan,
    OrchestrationTask,
    VisualWorkspace,
    VoiceScript,
    VoiceSegment,
    WorkspaceBlock,
)

from app.api.simulations import build_sim_blocks_for_topic
from app.core.cache import brain_response_cache
from app.core.config import Settings, get_settings
from app.edu.lecture_generator import build_adaptive_lecture_blocks, build_interruption_blocks
from app.organs import (
    BaseOrganAdapter,
    CppComputeAdapter,
    GeminiAdapter,
    GptOssAdapter,
    OllamaAdapter,
    OrganResult,
    PerplexityAdapter,
    SciPyVerifierAdapter,
    run_with_timeout_and_retries,
)
from app.prompts import (
    MasterBrainRouterOutput,
    PromptValidationError,
    get_prompt,
    validate_prompt_json,
)


@dataclass
class ConcurrencyLimits:
    llm: asyncio.Semaphore = field(default_factory=lambda: asyncio.Semaphore(4))
    compute: asyncio.Semaphore = field(default_factory=lambda: asyncio.Semaphore(4))
    render: asyncio.Semaphore = field(default_factory=lambda: asyncio.Semaphore(2))
    io: asyncio.Semaphore = field(default_factory=lambda: asyncio.Semaphore(6))

    def for_group(self, group: str) -> asyncio.Semaphore:
        return getattr(self, group, self.llm)


def _infer_math_problem_kind(text: str) -> str:
    lowered = text.lower()
    if "escape velocity" in lowered:
        return "escape_velocity"
    if any(k in lowered for k in ("hohmann", "orbit", "delta-v", "kepler")):
        return "orbital_hohmann"
    if any(k in lowered for k in ("projectile", "ballistic", "launch angle")):
        return "projectile_motion"
    if any(k in lowered for k in ("integral", "integrate")):
        return "definite_integral"
    return "orbital_hohmann"


class BrainOrchestrator:
    """Coordinates APOLLON's AI, research, SciPy, and C++ organs asynchronously."""

    def __init__(
        self,
        settings: Settings | None = None,
        adapters: dict[str, BaseOrganAdapter] | None = None,
        limits: ConcurrencyLimits | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._has_custom_adapters = adapters is not None
        self._adapters: dict[str, BaseOrganAdapter] = adapters or {
            "ollama": OllamaAdapter(self._settings),
            "gpt_oss": GptOssAdapter(self._settings),
            "perplexity": PerplexityAdapter(self._settings),
            "gemini": GeminiAdapter(self._settings),
            "scipy": SciPyVerifierAdapter(),
            "cpp": CppComputeAdapter(),
        }
        self._limits = limits or ConcurrencyLimits()

    def get_adapter_status(self) -> dict[str, dict[str, Any]]:
        """Report adapter readiness (never exposing secret values)."""
        return {
            name: {
                "live_configured": adapter.is_live_configured(),
                "mock_fallback_enabled": self._settings.allow_mock_providers,
            }
            for name, adapter in self._adapters.items()
        }

    async def plan_request(
        self,
        *,
        request_id: str,
        conversation_id: str,
        user_id: str,
        mode: LearningMode,
        user_text: str,
        visuals_enabled: bool = True,
    ) -> tuple[OrchestrationPlan, MasterBrainRouterOutput, OrganResult]:
        """Classify request with Prompt #1 and build an OrchestrationPlan DAG."""
        router_prompt = get_prompt("01_master_brain_router")
        ollama = self._adapters["ollama"]
        route_res = await run_with_timeout_and_retries(
            organ_name="ollama",
            coro_factory=lambda: ollama.execute(
                {
                    "system_prompt": router_prompt.body,
                    "user_prompt": user_text,
                    "mode": mode,
                    "expect_json": True,
                }
            ),
            timeout_ms=15_000,
            max_retries=1,
            semaphore=self._limits.for_group("llm"),
        )

        try:
            validated_route = validate_prompt_json("01_master_brain_router", route_res.payload)
            assert isinstance(validated_route, MasterBrainRouterOutput)
        except (PromptValidationError, AssertionError):
            validated_route = MasterBrainRouterOutput(
                subject="engineering_science",
                topic="Scientific Inquiry",
                complexity="medium",
                requires_research=False,
                requires_math_verification=any(
                    k in user_text.lower()
                    for k in ("calculate", "derive", "orbit", "velocity", "projectile", "integral")
                ),
                requires_cpp_kernel=False,
                requires_visual_2d=visuals_enabled and mode not in ("quick", "theory"),
                requires_sim_3d=False,
                requires_manim=False,
                suggested_organs=["ollama", "gpt_oss"],
                routing_rationale="Deterministic router fallback after invalid route payload.",
            )

        # Enforce deterministic mode guardrails
        strategy = MODE_STRATEGY_MAP[mode]
        req_visual_2d = visuals_enabled and validated_route.requires_visual_2d
        req_sim_3d = visuals_enabled and validated_route.requires_sim_3d
        req_manim = visuals_enabled and validated_route.requires_manim
        if mode == "theory":
            req_sim_3d = False
            req_manim = False
        elif mode == "quick":
            req_sim_3d = False
            req_manim = False

        tasks: list[OrchestrationTask] = [
            OrchestrationTask(
                task_id="t_reasoning",
                organ="gpt_oss",
                prompt_id="07_dual_channel_response_synthesizer",
                depends_on=[],
                concurrency_group="llm",
                timeout_ms=35_000,
                max_retries=1,
                required=True,
                payload={
                    "user_prompt": user_text,
                    "subject": validated_route.subject,
                    "mode": mode,
                },
            )
        ]

        if validated_route.requires_research:
            tasks.append(
                OrchestrationTask(
                    task_id="t_research",
                    organ="perplexity",
                    prompt_id="04_research_source_evaluator",
                    depends_on=[],
                    concurrency_group="io",
                    timeout_ms=20_000,
                    max_retries=2,
                    required=False,
                    payload={
                        "query": user_text,
                        "system_prompt": get_prompt("04_research_source_evaluator").body,
                    },
                )
            )

        if mode in ("masterclass", "direct"):
            tasks.append(
                OrchestrationTask(
                    task_id="t_gemini_comp",
                    organ="gemini",
                    prompt_id="07_dual_channel_response_synthesizer",
                    depends_on=[],
                    concurrency_group="llm",
                    timeout_ms=25_000,
                    max_retries=1,
                    required=False,
                    payload={"user_prompt": user_text, "mode": mode},
                )
            )

        if validated_route.requires_math_verification:
            math_kind = _infer_math_problem_kind(user_text)
            tasks.append(
                OrchestrationTask(
                    task_id="t_scipy",
                    organ="scipy",
                    prompt_id="05_math_verification_agent",
                    depends_on=["t_reasoning"],
                    concurrency_group="compute",
                    timeout_ms=10_000,
                    max_retries=1,
                    required=True,
                    payload={"problem_kind": math_kind},
                )
            )

        if validated_route.requires_cpp_kernel or (
            validated_route.subject == "aerospace_engineering" and mode in ("masterclass", "direct")
        ):
            tasks.append(
                OrchestrationTask(
                    task_id="t_cpp",
                    organ="cpp",
                    prompt_id="05_math_verification_agent",
                    depends_on=["t_reasoning"],
                    concurrency_group="compute",
                    timeout_ms=10_000,
                    max_retries=1,
                    required=False,
                    payload={"steps": 60},
                )
            )

        plan = OrchestrationPlan(
            plan_id=str(uuid4()),
            request_id=request_id,
            conversation_id=conversation_id,
            user_id=user_id,
            mode=mode,
            strategy=strategy,
            subject=validated_route.subject,
            complexity=validated_route.complexity,
            requires_research=validated_route.requires_research,
            requires_math_verification=validated_route.requires_math_verification,
            requires_visual_2d=req_visual_2d,
            requires_sim_3d=req_sim_3d,
            requires_manim=req_manim,
            tasks=tasks,
        )
        return plan, validated_route, route_res

    async def execute_plan(
        self,
        plan: OrchestrationPlan,
        *,
        llm_proposed_value: float | None = None,
        llm_proposed_unit: str | None = None,
    ) -> dict[str, OrganResult]:
        """Execute DAG tasks respecting dependencies, semaphores, timeouts, and retries."""
        completed: dict[str, OrganResult] = {}
        remaining = {t.task_id: t for t in plan.tasks}

        while remaining:
            ready = [
                task
                for task in remaining.values()
                if all(dep in completed for dep in task.depends_on)
            ]
            if not ready:
                raise RuntimeError("Cyclic or unsatisfied dependency in OrchestrationPlan")

            async def _run_task(task: OrchestrationTask) -> tuple[str, OrganResult]:
                adapter = self._adapters.get(task.organ)
                if adapter is None:
                    return (
                        task.task_id,
                        OrganResult(
                            organ=task.organ,
                            status="failed",
                            is_mock=False,
                            provider_label=f"missing:{task.organ}",
                            error=f"No adapter registered for organ '{task.organ}'",
                        ),
                    )
                payload = dict(task.payload)
                if task.organ == "scipy" and llm_proposed_value is not None:
                    payload["llm_proposed_value"] = llm_proposed_value
                    if llm_proposed_unit:
                        payload["llm_proposed_unit"] = llm_proposed_unit

                res = await run_with_timeout_and_retries(
                    organ_name=task.organ,
                    coro_factory=lambda a=adapter, p=payload: a.execute(p),
                    timeout_ms=task.timeout_ms,
                    max_retries=task.max_retries,
                    semaphore=self._limits.for_group(task.concurrency_group),
                )
                return task.task_id, res

            batch_results = await asyncio.gather(
                *(_run_task(t) for t in ready),
                return_exceptions=False,
            )
            for task_id, res in batch_results:
                completed[task_id] = res
                remaining.pop(task_id, None)

        return completed

    async def run_turn(
        self,
        *,
        conversation_id: str,
        user_id: str,
        mode: LearningMode,
        user_text: str,
        attachments: list[AttachmentMetadata] | None = None,
        visuals_enabled: bool = True,
        declared_level: str | None = None,
        diagnostic_state: DiagnosticStateSummary | None = None,
        diagnostic_question: str = "",
        profile: CognitiveProfile | None = None,
        interrupt_context: InterruptContext | None = None,
        assessment_question: AssessmentQuestion | None = None,
        llm_proposed_value: float | None = None,
        llm_proposed_unit: str | None = None,
        on_status: Callable[[str, str], Awaitable[None]] | None = None,
    ) -> DualChannelResponse:
        """Orchestrate a full learning turn and emit a validated DualChannelResponse."""
        start = time.perf_counter()
        request_id = str(uuid4())
        attachments = attachments or []

        cache_key: str | None = None
        if (
            not self._has_custom_adapters
            and not attachments
            and interrupt_context is None
            and diagnostic_state is None
            and assessment_question is None
            and mode in ("quick", "theory")
        ):
            raw_key = json.dumps(
                {
                    "mode": mode,
                    "text": user_text.strip(),
                    "visuals": visuals_enabled,
                    "level": profile.current_knowledge_level if profile else "",
                    "allow_mock": self._settings.allow_mock_providers,
                },
                sort_keys=True,
            )
            cache_key = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
            cached_payload = brain_response_cache.get(cache_key)
            if isinstance(cached_payload, dict):
                cloned = dict(cached_payload)
                cloned["response_id"] = request_id
                cloned["conversation_id"] = conversation_id
                cloned["message_id"] = str(uuid4())
                meta = dict(cloned["metadata"])
                meta["cached"] = True
                meta["latency_ms"] = max(0, int((time.perf_counter() - start) * 1000))
                cloned["metadata"] = meta
                return DualChannelResponse.model_validate(cloned)

        if interrupt_context is not None:
            if on_status:
                await on_status("interrupt", f"Clarifying {interrupt_context.target_label}...")
            int_blocks, int_voice = build_interruption_blocks(
                interrupt=interrupt_context,
                user_text=user_text,
                profile=profile,
            )
            elapsed_ms = max(1, int((time.perf_counter() - start) * 1000))
            return DualChannelResponse(
                response_id=request_id,
                conversation_id=conversation_id,
                message_id=str(uuid4()),
                mode=mode,
                strategy=MODE_STRATEGY_MAP[mode],
                voice_script=VoiceScript(
                    text=int_voice,
                    segments=[
                        VoiceSegment(
                            id="seg_1",
                            text=int_voice,
                            target_block_id=int_blocks[0].id if int_blocks else None,
                        )
                    ],
                    estimated_duration_sec=round(max(2.0, len(int_voice.split()) / 2.6), 1),
                ),
                visual_workspace=VisualWorkspace(
                    title=f"Clarification: {interrupt_context.target_label}",
                    blocks=int_blocks,
                    citations=[],
                    diagnostic_state=diagnostic_state,
                ),
                metadata=DualChannelMetadata(
                    organs_used=["ollama"],
                    verification_status="conceptual",
                    latency_ms=elapsed_ms,
                ),
            )

        if on_status:
            await on_status("routing", f"Classifying request under `{mode}` mode...")

        plan, route_out, route_res = await self.plan_request(
            request_id=request_id,
            conversation_id=conversation_id,
            user_id=user_id,
            mode=mode,
            user_text=user_text,
            visuals_enabled=visuals_enabled,
        )

        # Masterclass diagnostic turn returns an immediate adaptive open-ended question
        if mode == "masterclass" and diagnostic_state and diagnostic_state.active:
            elapsed_ms = max(1, int((time.perf_counter() - start) * 1000))
            title = (
                f"Masterclass Diagnostic "
                f"({diagnostic_state.question_index}/{diagnostic_state.max_questions})"
            )
            voice_text = (
                f"Welcome to Masterclass mode. Let us calibrate your starting point in "
                f"{plan.subject.replace('_', ' ')}. "
                f"Question {diagnostic_state.question_index}: {diagnostic_question}"
            )
            return DualChannelResponse(
                response_id=request_id,
                conversation_id=conversation_id,
                message_id=str(uuid4()),
                mode=mode,
                strategy=plan.strategy,
                voice_script=VoiceScript(
                    text=voice_text,
                    segments=[
                        VoiceSegment(id="seg_1", text=voice_text, target_block_id="blk_diag")
                    ],
                    estimated_duration_sec=round(max(2.0, len(voice_text.split()) / 2.6), 1),
                ),
                visual_workspace=VisualWorkspace(
                    title=title,
                    blocks=[
                        WorkspaceBlock(
                            id="blk_head",
                            type="heading",
                            section_index=1,
                            content={"text": title, "level": 2},
                        ),
                        WorkspaceBlock(
                            id="blk_diag",
                            type="assessment_prompt",
                            section_index=2,
                            interruptible_label="Diagnostic Question",
                            content={
                                "prompt": diagnostic_question,
                                "format": "open_ended",
                                "step": diagnostic_state.question_index,
                                "max_steps": diagnostic_state.max_questions,
                                "note": "Respond naturally by text or voice.",
                            },
                        ),
                    ],
                    citations=[],
                    diagnostic_state=diagnostic_state,
                ),
                metadata=DualChannelMetadata(
                    organs_used=["ollama"],
                    verification_status="conceptual",
                    mocked_providers=[route_res.provider_label] if route_res.is_mock else [],
                    latency_ms=elapsed_ms,
                ),
            )

        if on_status:
            organ_names = ", ".join(t.organ for t in plan.tasks)
            await on_status("orchestrating", f"Running organs concurrently: {organ_names}")

        results = await self.execute_plan(
            plan,
            llm_proposed_value=llm_proposed_value,
            llm_proposed_unit=llm_proposed_unit,
        )

        # Aggregate organs, degraded components, mocks, citations, and SciPy/C++ results
        organs_used: list[str] = ["ollama"]
        mocked_providers: list[str] = [route_res.provider_label] if route_res.is_mock else []
        degraded_components: list[str] = []
        reconciliation_notes: list[str] = []
        disagreement_reconciled = False
        citations: list[Citation] = []
        scipy_res = results.get("t_scipy")
        cpp_res = results.get("t_cpp")
        reasoning_res = results.get("t_reasoning")
        research_res = results.get("t_research")

        for task in plan.tasks:
            res = results.get(task.task_id)
            if not res:
                continue
            if res.status == "succeeded":
                if res.organ not in organs_used:
                    organs_used.append(res.organ)
                if res.is_mock and res.provider_label not in mocked_providers:
                    mocked_providers.append(res.provider_label)
            else:
                degraded_components.append(f"{res.organ}:{res.status}")

        reasoning_failed = not (reasoning_res and reasoning_res.status == "succeeded")
        reasoning_text = (
            str(reasoning_res.payload.get("text", reasoning_res.raw_text))
            if not reasoning_failed
            else (
                "AI reasoning provider currently unavailable "
                f"({', '.join(degraded_components) or 'outage'}). "
                f"Presenting safe local study scaffold for {route_out.topic}."
            )
        )

        verification_status = "partial" if reasoning_failed else "conceptual"
        scipy_summary_spoken = ""
        scipy_payload: dict[str, Any] | None = None
        if scipy_res and scipy_res.status == "succeeded":
            verification_status = "scipy_verified"
            scipy_payload = scipy_res.payload
            rec = scipy_payload.get("reconciliation") or {}
            if rec.get("reconciled"):
                disagreement_reconciled = True
                if rec.get("note"):
                    reconciliation_notes.append(str(rec["note"]))
            elif rec.get("note"):
                reconciliation_notes.append(str(rec["note"]))

            val = scipy_payload.get("value")
            unit = scipy_payload.get("unit")
            scipy_summary_spoken = (
                f" Verified deterministic SciPy calculation yields {val:.4g} {unit}."
                if isinstance(val, int | float)
                else ""
            )

        cpp_payload: dict[str, Any] | None = None
        if cpp_res and cpp_res.status == "succeeded":
            cpp_payload = cpp_res.payload
            if cpp_payload.get("cpp_extension_active"):
                verification_status = "cpp_verified"

        if research_res and research_res.status == "succeeded":
            for raw_cit in research_res.payload.get("citations", []):
                try:
                    citations.append(Citation.model_validate(raw_cit))
                except Exception:
                    continue

        blocks, lecture_voice = build_adaptive_lecture_blocks(
            mode=mode,
            subject=plan.subject,
            topic=route_out.topic,
            user_text=user_text,
            profile=profile,
            reasoning_text=reasoning_text,
            scipy_payload=scipy_payload,
            cpp_payload=cpp_payload,
            assessment_question=assessment_question,
            visuals_enabled=visuals_enabled,
        )

        if visuals_enabled and mode in ("masterclass", "direct"):
            try:
                sim_match = build_sim_blocks_for_topic(user_text)
                if sim_match is not None:
                    _, sim_bundle = sim_match
                    blocks.append(
                        WorkspaceBlock(
                            id="blk_diag2d",
                            type="diagram_2d",
                            section_index=11,
                            interruptible_label=sim_bundle.diagram_2d.title,
                            content=sim_bundle.diagram_2d.model_dump(),
                        )
                    )
                    blocks.append(
                        WorkspaceBlock(
                            id="blk_sim3d",
                            type="simulation_3d",
                            section_index=12,
                            interruptible_label=sim_bundle.sim_3d.title,
                            content=sim_bundle.sim_3d.model_dump(),
                        )
                    )
                    if "threejs" not in organs_used:
                        organs_used.append("threejs")
            except Exception as exc:
                degraded_components.append(f"visualization:{exc}")

        if attachments:
            blocks.append(
                WorkspaceBlock(
                    id="blk_att",
                    type="markdown",
                    section_index=2,
                    content={
                        "text": "Referenced uploads: " + ", ".join(a.filename for a in attachments)
                    },
                )
            )

        if declared_level and mode == "direct":
            blocks.append(
                WorkspaceBlock(
                    id="blk_lvl",
                    type="markdown",
                    section_index=3,
                    content={"text": f"**Declared background:** {declared_level}"},
                )
            )

        voice_text = f"{lecture_voice}{scipy_summary_spoken}"
        if disagreement_reconciled:
            voice_text += " Note that an initial model estimate was corrected using SciPy."

        elapsed_ms = max(1, int((time.perf_counter() - start) * 1000))
        response = DualChannelResponse(
            response_id=request_id,
            conversation_id=conversation_id,
            message_id=str(uuid4()),
            mode=mode,
            strategy=plan.strategy,
            voice_script=VoiceScript(
                text=voice_text,
                segments=[
                    VoiceSegment(
                        id="seg_1",
                        text=voice_text,
                        target_block_id=blocks[0].id if blocks else None,
                    )
                ],
                estimated_duration_sec=round(max(2.0, len(voice_text.split()) / 2.6), 1),
            ),
            visual_workspace=VisualWorkspace(
                title=f"{route_out.topic} — {mode.title()}",
                blocks=blocks,
                citations=citations,
                diagnostic_state=diagnostic_state,
            ),
            metadata=DualChannelMetadata(
                organs_used=organs_used,
                verification_status=verification_status,  # type: ignore[arg-type]
                disagreement_reconciled=disagreement_reconciled,
                reconciliation_notes=reconciliation_notes,
                degraded_components=degraded_components,
                mocked_providers=mocked_providers,
                cached=False,
                latency_ms=elapsed_ms,
            ),
        )
        validated = DualChannelResponse.model_validate(response.model_dump())
        if cache_key is not None and not degraded_components:
            brain_response_cache.set(cache_key, validated.model_dump())
        return validated
