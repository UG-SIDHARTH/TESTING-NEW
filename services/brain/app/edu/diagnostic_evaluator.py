"""Adaptive open-ended diagnostic interview evaluator for Masterclass (STUDY) mode."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from apollon_schemas import DiagnosticStateSummary, KnowledgeLevel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import DiagnosticSession
from app.edu.cognitive_profiler import update_profile_from_diagnostic
from app.prompts import DiagnosticEvaluatorOutput, validate_prompt_json

_UNKNOWN_PHRASES = (
    "i don't know",
    "i dont know",
    "idk",
    "no idea",
    "not sure",
    "no clue",
    "never learned",
    "don't understand",
)

_WRONG_SIGNALS = (
    "stays constant",
    "same at every radius",
    "speed increases further from sun",
    "heavier objects fall faster",
    "linear function of radius",
    "no energy needed",
    "force equals velocity",
    "zero acceleration",
)

_ADVANCED_SIGNALS = (
    "vis-viva",
    "conservation of angular momentum",
    "specific mechanical energy",
    "semi-major axis",
    "differential equation",
    "hamiltonian",
    "lagrangian",
    "inverse-square",
    "kepler",
    "gravitational potential",
    "momentum conservation",
    "euler-lagrange",
    "vector field",
    "divergence",
    "sqrt(2gm/r)",
    "1/r",
)


@dataclass(frozen=True)
class DiagnosticTurnOutcome:
    state: DiagnosticStateSummary
    evaluation: DiagnosticEvaluatorOutput
    determined_level: KnowledgeLevel | None


def evaluate_diagnostic_answer(
    *,
    subject: str,
    topic: str,
    step: int,
    max_steps: int,
    student_text: str,
    history: list[dict],
) -> DiagnosticEvaluatorOutput:
    """Evaluate an open-ended student response and pick the next adaptive question."""
    lowered = student_text.strip().lower()

    if any(p in lowered for p in ("skip diagnostic", "just teach", "start lecture", "skip")):
        out = {
            "evaluation_tier": "partial",
            "identified_gaps": [],
            "mastered_signals": [],
            "difficulty_delta": 0,
            "ready_for_lecture": True,
            "next_question_text": None,
            "rationale": "Student requested proceeding directly into the lecture.",
        }
        return validate_prompt_json("02_diagnostic_interview_evaluator", out)  # type: ignore[return-value]

    if any(phrase in lowered for phrase in _UNKNOWN_PHRASES) or len(lowered) < 3:
        tier: Literal["unknown", "wrong", "partial", "correct_advanced"] = "unknown"
        delta: Literal[-1, 0, 1] = -1
        gaps = [f"{subject}_foundational_intuition"]
        mastered: list[str] = []
        next_q = (
            "That is completely fine — we will build from first principles together. "
            "Have you seen basic algebra or everyday motion examples (speed, distance, time) "
            f"that we can connect to {topic}?"
        )
        rationale = "Student expressed uncertainty; warmly stepping down to foundational check."
    elif any(sig in lowered for sig in _WRONG_SIGNALS):
        tier = "wrong"
        delta = -1
        gaps = [f"{subject}_core_physical_law_misconception"]
        mastered = []
        next_q = (
            "Thank you for sharing your intuition — that highlights a super common misconception. "
            "Think about energy or force conservation: what happens when an object moves farther "
            "away from an attracting source?"
        )
        rationale = "Identified misconception; probing underlying conservation prerequisite."
    elif sum(1 for sig in _ADVANCED_SIGNALS if sig in lowered) >= 1 or (
        len(lowered.split()) >= 14
        and ("energy" in lowered or "conservation" in lowered or "rate" in lowered)
    ):
        tier = "correct_advanced"
        delta = 1
        gaps = []
        mastered = [f"{subject}_core_principles"]
        next_q = (
            "Strong grasp of the governing relationship. Let us step up: how would you express "
            "the boundary conditions or units if a key parameter changes by a factor of two?"
        )
        rationale = (
            "Student demonstrated accurate advanced/university reasoning; raising difficulty."
        )
    else:
        tier = "partial"
        delta = 0
        gaps = [f"{subject}_quantitative_formulation"]
        mastered = [f"{subject}_qualitative_familiarity"]
        next_q = (
            "You have the right qualitative direction. Which mathematical relationship or "
            "variables do you think govern the exact magnitude here?"
        )
        rationale = "Partial conceptual understanding; probing exact quantitative gap."

    advanced_count = sum(1 for h in history if h.get("tier") == "correct_advanced") + (
        1 if tier == "correct_advanced" else 0
    )
    ready = step >= max_steps or (tier == "correct_advanced" and advanced_count >= 2)
    out = {
        "evaluation_tier": tier,
        "identified_gaps": gaps,
        "mastered_signals": mastered,
        "difficulty_delta": delta,
        "ready_for_lecture": ready,
        "next_question_text": None if ready else next_q,
        "rationale": rationale,
    }
    return validate_prompt_json("02_diagnostic_interview_evaluator", out)  # type: ignore[return-value]


def _derive_level(history: list[dict]) -> tuple[KnowledgeLevel, list[str], list[str]]:
    tiers = [h.get("tier") for h in history if h.get("tier")]
    mastered: list[str] = []
    gaps: list[str] = []
    for h in history:
        mastered.extend(h.get("mastered", []))
        gaps.extend(h.get("gaps", []))

    adv = tiers.count("correct_advanced")
    wrong_or_unk = tiers.count("wrong") + tiers.count("unknown")
    if adv >= 2 and wrong_or_unk == 0:
        level: KnowledgeLevel = "university"
    elif adv >= 1 and wrong_or_unk <= 1:
        level = "intermediate"
    elif wrong_or_unk >= max(1, len(tiers) // 2):
        level = "foundational"
    else:
        level = "developing"
    return level, list(dict.fromkeys(mastered)), list(dict.fromkeys(gaps))


async def advance_diagnostic_turn(
    session: AsyncSession,
    *,
    conversation_id: str,
    user_id: str,
    subject: str,
    topic: str,
    user_text: str,
) -> DiagnosticTurnOutcome:
    """Advance or initialize an open-ended Masterclass diagnostic interview."""
    diag = await session.scalar(
        select(DiagnosticSession).where(DiagnosticSession.conversation_id == conversation_id)
    )
    if diag is None:
        first_q = (
            f"Before we structure your Masterclass lecture on {topic}, tell me in your own words: "
            f"what core principle or physical intuition do you already associate with "
            f"{subject.replace('_', ' ')}?"
        )
        diag = DiagnosticSession(
            conversation_id=conversation_id,
            user_id=user_id,
            subject=subject,
            status="in_progress",
            current_step=1,
            max_steps=5,
            qa_history_json=[{"step": 1, "question": first_q, "prompt": user_text}],
            identified_gaps_json=[],
        )
        session.add(diag)
        await session.flush()
        eval_out = DiagnosticEvaluatorOutput(
            evaluation_tier="initial",
            identified_gaps=[],
            mastered_signals=[],
            difficulty_delta=0,
            ready_for_lecture=False,
            next_question_text=first_q,
            rationale="Initiated adaptive open-ended Masterclass diagnostic interview.",
        )
        return DiagnosticTurnOutcome(
            state=DiagnosticStateSummary(
                active=True,
                question_index=1,
                max_questions=diag.max_steps,
                question_type="open_ended",
                status="in_progress",
            ),
            evaluation=eval_out,
            determined_level=None,
        )

    if diag.status != "in_progress":
        level: KnowledgeLevel = diag.determined_level or "intermediate"  # type: ignore[assignment]
        return DiagnosticTurnOutcome(
            state=DiagnosticStateSummary(
                active=False,
                question_index=diag.current_step,
                max_questions=diag.max_steps,
                question_type="open_ended",
                status="completed",
            ),
            evaluation=DiagnosticEvaluatorOutput(
                evaluation_tier="correct_advanced",
                identified_gaps=[],
                mastered_signals=[],
                difficulty_delta=0,
                ready_for_lecture=True,
                next_question_text=None,
                rationale="Diagnostic already completed for this session.",
            ),
            determined_level=level,
        )

    history = list(diag.qa_history_json or [])
    eval_out = evaluate_diagnostic_answer(
        subject=subject,
        topic=topic,
        step=diag.current_step,
        max_steps=diag.max_steps,
        student_text=user_text,
        history=history,
    )
    history.append(
        {
            "step": diag.current_step,
            "answer": user_text,
            "tier": eval_out.evaluation_tier,
            "gaps": eval_out.identified_gaps,
            "mastered": eval_out.mastered_signals,
            "next_question": eval_out.next_question_text,
        }
    )
    diag.qa_history_json = history

    if eval_out.ready_for_lecture:
        level, mastered, gaps = _derive_level(history)
        diag.status = "completed"
        diag.determined_level = level
        diag.identified_gaps_json = gaps
        await session.flush()
        await update_profile_from_diagnostic(
            session,
            user_id=user_id,
            subject=subject,
            determined_level=level,
            mastered_signals=mastered,
            identified_gaps=gaps,
        )
        return DiagnosticTurnOutcome(
            state=DiagnosticStateSummary(
                active=False,
                question_index=diag.current_step,
                max_questions=diag.max_steps,
                question_type="open_ended",
                status="completed",
            ),
            evaluation=eval_out,
            determined_level=level,
        )

    diag.current_step += 1
    await session.flush()
    return DiagnosticTurnOutcome(
        state=DiagnosticStateSummary(
            active=True,
            question_index=diag.current_step,
            max_questions=diag.max_steps,
            question_type="open_ended",
            status="in_progress",
        ),
        evaluation=eval_out,
        determined_level=None,
    )
