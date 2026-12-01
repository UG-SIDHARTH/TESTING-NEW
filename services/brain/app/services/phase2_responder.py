"""Phase 2 mode-differentiated responder producing validated DualChannelResponse."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncGenerator
from typing import Any
from uuid import uuid4

from apollon_schemas import (
    MODE_STRATEGY_MAP,
    AttachmentMetadata,
    DiagnosticStateSummary,
    DualChannelMetadata,
    DualChannelResponse,
    LearningMode,
    VisualWorkspace,
    VoiceScript,
    VoiceSegment,
    WorkspaceBlock,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import DiagnosticSession


def infer_subject(text: str) -> str:
    lowered = text.lower()
    mapping = [
        (("orbit", "kepler", "rocket", "thrust", "propulsion", "delta-v"), "aerospace_engineering"),
        (("quantum", "wavefunction", "schrodinger", "hamiltonian"), "quantum_mechanics"),
        (
            ("integral", "derivative", "gradient", "divergence", "curl", "ode"),
            "applied_mathematics",
        ),
        (("matrix", "eigen", "vector space", "tensor"), "linear_algebra"),
        (("force", "momentum", "torque", "kinematics", "projectile"), "classical_mechanics"),
        (("thermo", "entropy", "enthalpy", "carnot"), "thermodynamics"),
        (("reaction", "molecule", "orbital", "molar"), "chemistry"),
        (("history", "treaty", "empire", "revolution", "civilization"), "history"),
        (("algorithm", "complexity", "compiler", "concurrency"), "computer_science"),
    ]
    for keywords, subject in mapping:
        if any(kw in lowered for kw in keywords):
            return subject
    return "engineering_science"


def derive_conversation_title(prompt_text: str) -> str:
    cleaned = " ".join(prompt_text.strip().split())
    if not cleaned:
        return "Attachment Study Session"
    if len(cleaned) <= 56:
        return cleaned
    return f"{cleaned[:53].rstrip()}..."


def _diagnostic_question_for_step(subject: str, topic: str, step: int) -> str:
    readable_subject = subject.replace("_", " ")
    prompts = [
        (
            f"Before we build your Masterclass lecture on {topic}, tell me in your own words: "
            f"what core physical law or intuition do you already associate with {readable_subject}?"
        ),
        (
            "Which mathematical tools feel comfortable to you here "
            "(for example algebra, derivatives, integrals, or vectors)?"
        ),
        (
            "If one key variable in this system doubles, how do you expect the outcome to change, "
            "and why?"
        ),
        ("Where does this concept start feeling unclear or abstract for you right now?"),
        (
            "Last diagnostic check: would you prefer we focus first on physical intuition, "
            "step-by-step equation derivations, or numerical applications?"
        ),
    ]
    idx = min(max(step - 1, 0), len(prompts) - 1)
    return prompts[idx]


async def _advance_masterclass_diagnostic(
    session: AsyncSession,
    conversation_id: str,
    user_id: str,
    subject: str,
    user_text: str,
) -> tuple[DiagnosticStateSummary, str]:
    diag = await session.scalar(
        select(DiagnosticSession).where(DiagnosticSession.conversation_id == conversation_id)
    )
    if diag is None:
        diag = DiagnosticSession(
            conversation_id=conversation_id,
            user_id=user_id,
            subject=subject,
            status="in_progress",
            current_step=1,
            max_steps=5,
            qa_history_json=[{"turn": 1, "student_prompt": user_text}],
            identified_gaps_json=[],
        )
        session.add(diag)
        await session.flush()
        question = _diagnostic_question_for_step(subject, derive_conversation_title(user_text), 1)
        return (
            DiagnosticStateSummary(
                active=True,
                question_index=1,
                max_questions=diag.max_steps,
                question_type="open_ended",
                status="in_progress",
            ),
            question,
        )

    if diag.status == "in_progress":
        next_step = diag.current_step + 1
        history = list(diag.qa_history_json or [])
        history.append({"turn": next_step, "student_answer": user_text})
        diag.qa_history_json = history

        lowered = user_text.lower()
        wants_skip = any(
            phrase in lowered for phrase in ("skip diagnostic", "just teach", "start lecture")
        )
        if next_step > diag.max_steps or wants_skip:
            diag.status = "completed"
            diag.determined_level = "intermediate"
            await session.flush()
            return (
                DiagnosticStateSummary(
                    active=False,
                    question_index=diag.current_step,
                    max_questions=diag.max_steps,
                    question_type="open_ended",
                    status="completed",
                ),
                "",
            )

        diag.current_step = next_step
        await session.flush()
        question = _diagnostic_question_for_step(subject, diag.subject.replace("_", " "), next_step)
        return (
            DiagnosticStateSummary(
                active=True,
                question_index=next_step,
                max_questions=diag.max_steps,
                question_type="open_ended",
                status="in_progress",
            ),
            question,
        )

    return (
        DiagnosticStateSummary(
            active=False,
            question_index=diag.current_step,
            max_questions=diag.max_steps,
            question_type="open_ended",
            status="completed",
        ),
        "",
    )


def _build_mode_content(
    *,
    mode: LearningMode,
    subject: str,
    user_text: str,
    attachments: list[AttachmentMetadata],
    visuals_enabled: bool,
    declared_level: str | None,
    diag_state: DiagnosticStateSummary | None,
    diag_question: str,
) -> tuple[str, str, list[WorkspaceBlock]]:
    attachment_note = (
        f" Attached {len(attachments)} file(s): "
        + ", ".join(att.filename for att in attachments)
        + "."
        if attachments
        else ""
    )

    if mode == "masterclass":
        if diag_state and diag_state.active:
            title = (
                f"Masterclass Diagnostic ({diag_state.question_index}/{diag_state.max_questions})"
            )
            voice_text = (
                "Welcome to Masterclass mode. Let us calibrate your starting point in "
                f"{subject.replace('_', ' ')}. "
                f"Question {diag_state.question_index}: {diag_question}"
            )
            blocks = [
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
                        "prompt": diag_question,
                        "format": "open_ended",
                        "step": diag_state.question_index,
                        "max_steps": diag_state.max_questions,
                        "note": f"Respond naturally by text or voice.{attachment_note}",
                    },
                ),
            ]
            return title, voice_text, blocks

        title = f"Masterclass Lecture — {subject.replace('_', ' ').title()}"
        voice_text = (
            f"Diagnostic complete. Moving into your tailored Masterclass lecture on "
            f"{user_text[:100]}. Notice how the foundation connects to governing principles "
            f"and physical meaning."
        )
        blocks = [
            WorkspaceBlock(
                id="blk_1",
                type="heading",
                section_index=1,
                content={"text": title, "level": 2},
            ),
            WorkspaceBlock(
                id="blk_2",
                type="markdown",
                section_index=3,
                interruptible_label="Prerequisites & Foundation",
                content={
                    "text": (
                        "Your diagnostic profile is established for "
                        f"**{subject.replace('_', ' ')}**. Phase 2 streams the live dual-channel "
                        "structure; Phase 3 connects full Brain LLM synthesis, Perplexity primary "
                        f"citations, and SciPy verification.{attachment_note}"
                    )
                },
            ),
            WorkspaceBlock(
                id="blk_3",
                type="derivation_step",
                section_index=8,
                interruptible_label="Structured Derivation Flow",
                content={
                    "title": "Core Reasoning Path",
                    "steps": [
                        "1. Identify known quantities, boundary conditions, and units.",
                        "2. Apply governing conservation or constitutive principles.",
                        "3. Verify numerical magnitudes through SciPy computation (Phase 3).",
                    ],
                },
            ),
        ]
        return title, voice_text, blocks

    if mode == "quick":
        title = "Quick Answer"
        voice_text = (
            f"Here is your direct Quick Answer regarding {user_text[:90]}. "
            f"No diagnostic questions are required in Quick mode."
        )
        blocks = [
            WorkspaceBlock(
                id="blk_q1",
                type="heading",
                section_index=1,
                content={"text": "Direct Answer Summary", "level": 2},
            ),
            WorkspaceBlock(
                id="blk_q2",
                type="markdown",
                section_index=6,
                interruptible_label="Concise Breakdown",
                content={
                    "text": (
                        f"**Query:** {user_text}\n\n"
                        f"**Strategy:** `INSTANT` (skips diagnostic interview and animations). "
                        f"Phase 2 confirms end-to-end streaming and persistence; Phase 3 attaches "
                        f"live LLM + SciPy deterministic calculation verification.{attachment_note}"
                    )
                },
            ),
        ]
        return title, voice_text, blocks

    if mode == "theory":
        title = f"Theory & Concepts — {subject.replace('_', ' ').title()}"
        voice_text = (
            "In Theory mode, we focus on conceptual foundations without spinning up "
            "three-dimensional simulations unless you specifically ask for one."
        )
        blocks = [
            WorkspaceBlock(
                id="blk_t1",
                type="heading",
                section_index=1,
                content={"text": title, "level": 2},
            ),
            WorkspaceBlock(
                id="blk_t2",
                type="markdown",
                section_index=5,
                interruptible_label="Conceptual Framework",
                content={
                    "text": (
                        "**Strategy:** `ASK` with **non-visual routing** (3D simulation skipped). "
                        "Tell me whether you want an intuitive historical view, rigorous "
                        "formalism, or comparative research framing for: "
                        f"_{user_text}_.{attachment_note}"
                    )
                },
            ),
        ]
        return title, voice_text, blocks

    # mode == "direct"
    level_label = declared_level or "Self-declared level from prompt"
    title = f"Direct Lecture — {subject.replace('_', ' ').title()}"
    voice_text = (
        "Starting Direct Lecture immediately without diagnostic questions, calibrated to your "
        "stated background."
    )
    blocks = [
        WorkspaceBlock(
            id="blk_d1",
            type="heading",
            section_index=1,
            content={"text": title, "level": 2},
        ),
        WorkspaceBlock(
            id="blk_d2",
            type="markdown",
            section_index=4,
            interruptible_label="Direct Teaching Entry",
            content={
                "text": (
                    f"**Strategy:** `STUDY` (Diagnostic bypassed · `{level_label}` · "
                    f"Visuals `{'Enabled' if visuals_enabled else 'Disabled'}`).\n\n"
                    f"Proceeding directly into principles, derivations, and physical meaning for: "
                    f"**{user_text}**.{attachment_note}"
                )
            },
        ),
        WorkspaceBlock(
            id="blk_d3",
            type="derivation_step",
            section_index=10,
            interruptible_label="Physical Interpretation",
            content={
                "title": "Lecture Modules Queued",
                "steps": [
                    "Governing Principles & Definitions",
                    "Step-by-Step Mathematical Derivation",
                    "Physical Meaning & Real-World Applications",
                ],
            },
        ),
    ]
    return title, voice_text, blocks


async def stream_phase2_turn(
    *,
    session: AsyncSession,
    conversation_id: str,
    user_id: str,
    mode: LearningMode,
    user_text: str,
    attachments: list[AttachmentMetadata],
    visuals_enabled: bool,
    declared_level: str | None,
) -> AsyncGenerator[tuple[str, dict[str, Any]], None]:
    """Stream SSE stages and emit a strictly validated DualChannelResponse."""
    start = time.perf_counter()
    strategy = MODE_STRATEGY_MAP[mode]
    subject = infer_subject(user_text)

    yield (
        "status",
        {
            "stage": "routing",
            "detail": f"Mode `{mode}` mapped to backend strategy `{strategy}` ({subject}).",
        },
    )
    await asyncio.sleep(0.03)

    diag_state: DiagnosticStateSummary | None = None
    diag_question = ""
    if mode == "masterclass":
        yield ("status", {"stage": "diagnostic", "detail": "Updating adaptive diagnostic state..."})
        diag_state, diag_question = await _advance_masterclass_diagnostic(
            session=session,
            conversation_id=conversation_id,
            user_id=user_id,
            subject=subject,
            user_text=user_text,
        )
    elif mode == "direct":
        diag_state = DiagnosticStateSummary(
            active=False,
            question_index=0,
            max_questions=6,
            question_type="open_ended",
            status="skipped",
        )

    title, voice_text, blocks = _build_mode_content(
        mode=mode,
        subject=subject,
        user_text=user_text,
        attachments=attachments,
        visuals_enabled=visuals_enabled,
        declared_level=declared_level,
        diag_state=diag_state,
        diag_question=diag_question,
    )

    yield ("status", {"stage": "synthesizing", "detail": "Streaming dual-channel response..."})
    words = voice_text.split(" ")
    chunk_size = 5
    for idx in range(0, len(words), chunk_size):
        chunk = " ".join(words[idx : idx + chunk_size])
        suffix = " " if idx + chunk_size < len(words) else ""
        yield ("delta", {"text_chunk": chunk + suffix})
        await asyncio.sleep(0.02)

    elapsed_ms = max(1, int((time.perf_counter() - start) * 1000))
    response_obj = DualChannelResponse(
        response_id=str(uuid4()),
        conversation_id=conversation_id,
        message_id=str(uuid4()),
        mode=mode,
        strategy=strategy,
        voice_script=VoiceScript(
            text=voice_text,
            segments=[
                VoiceSegment(
                    id="seg_1",
                    text=voice_text,
                    target_block_id=blocks[0].id if blocks else None,
                )
            ],
            estimated_duration_sec=round(max(2.0, len(words) / 2.6), 1),
        ),
        visual_workspace=VisualWorkspace(
            title=title,
            blocks=blocks,
            citations=[],
            diagnostic_state=diag_state,
        ),
        metadata=DualChannelMetadata(
            organs_used=["phase2_stream_router"],
            verification_status="conceptual",
            disagreement_reconciled=False,
            reconciliation_notes=[],
            degraded_components=[],
            mocked_providers=["phase2-local-responder"],
            cached=False,
            latency_ms=elapsed_ms,
        ),
    )

    # Validate before returning/persisting per permanent rule #6.
    validated = DualChannelResponse.model_validate(response_obj.model_dump())
    yield ("validated_payload", {"response": validated.model_dump(), "subject": subject})
