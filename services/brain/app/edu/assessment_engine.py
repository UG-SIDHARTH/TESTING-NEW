"""Subject-appropriate assessment generator and deterministic/rubric evaluator."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from uuid import uuid4

from apollon_schemas import (
    AssessmentEvaluationResult,
    AssessmentQuestion,
    AssessmentResultRef,
    AssessmentSubmissionRequest,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.edu.cognitive_profiler import record_assessment_result
from app.organs.scipy_verifier import reconcile_llm_and_scipy, verify_escape_velocity

_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")


def generate_assessment_for_subject(subject: str, topic: str) -> AssessmentQuestion:
    """Select an assessment format tailored to the academic discipline (spec §5.3)."""
    if subject in ("history", "conceptual_sciences"):
        return AssessmentQuestion(
            id=f"q_{uuid4().hex[:8]}",
            subject=subject,
            topic=topic,
            format="essay",
            prompt=(
                f"In 3–5 sentences, explain the causal mechanisms and key limitations of {topic}, "
                "distinguishing established principles from assumptions."
            ),
            options=None,
            expected_unit=None,
            max_length_chars=2500,
            rubric_hint="Evaluates historical/conceptual causality, clarity, and nuance.",
        )

    if subject in ("applied_mathematics", "linear_algebra"):
        return AssessmentQuestion(
            id=f"q_{uuid4().hex[:8]}",
            subject=subject,
            topic=topic,
            format="short_answer",
            prompt=(
                f"Explain the boundary conditions and variable dependencies in {topic}, "
                "including how doubling the domain limit changes the result."
            ),
            options=None,
            expected_unit=None,
            max_length_chars=1200,
            rubric_hint="Evaluates mathematical rigor, variables, and boundary checks.",
        )

    # Engineering / orbital mechanics / physics: numerical + unit + reasoning
    return AssessmentQuestion(
        id=f"q_{uuid4().hex[:8]}",
        subject=subject,
        topic=topic,
        format="numerical_derivation",
        prompt=(
            "Compute Earth's surface escape velocity (in m/s or km/s) using v_e = sqrt(2*G*M/R) "
            "and briefly explain why launch mass cancels out."
        ),
        options=None,
        expected_unit="m/s",
        max_length_chars=1200,
        rubric_hint="SciPy-checked numerical accuracy + physical mass-cancellation reasoning.",
    )


async def evaluate_assessment_submission(
    session: AsyncSession,
    *,
    user_id: str,
    submission: AssessmentSubmissionRequest,
) -> AssessmentEvaluationResult:
    """Score an assessment submission and persist the result into CognitiveProfile."""
    answer = submission.answer_text.strip()
    lowered = answer.lower()
    gaps: list[str] = []
    max_score = 1.0

    if submission.format == "numerical_derivation":
        scipy_ref = verify_escape_velocity()
        nums = _NUMBER_RE.findall(answer)
        unit = "km/s" if "km/s" in lowered else "m/s"
        numeric_score = 0.0
        rec_note = "No numerical value detected."
        if nums:
            candidate = float(nums[0])
            rec = reconcile_llm_and_scipy(
                scipy_value=scipy_ref.value,
                scipy_unit="m/s",
                llm_value=candidate,
                llm_unit=unit,
                rel_tol=0.02,
            )
            if not rec.reconciled:
                numeric_score = 0.6
                rec_note = f"Numerical answer verified against SciPy ({scipy_ref.value:.1f} m/s)."
            else:
                gaps.append(f"{submission.subject}_numerical_accuracy")
                rec_note = rec.note or "Numerical value differed from SciPy."
        else:
            gaps.append(f"{submission.subject}_missing_calculation")

        reasoning_ok = any(
            kw in lowered for kw in ("cancel", "independent of mass", "both sides", "m cancels")
        )
        reason_score = 0.4 if reasoning_ok else 0.15 if len(answer.split()) >= 8 else 0.0
        if not reasoning_ok:
            gaps.append(f"{submission.subject}_mass_cancellation_reasoning")

        score = round(min(max_score, numeric_score + reason_score), 2)
        feedback = f"{rec_note} " + (
            "Mass cancellation reasoning is spot on."
            if reasoning_ok
            else "Include why spacecraft mass m cancels between kinetic and gravitational energy."
        )
    elif submission.format == "essay":
        words = len(answer.split())
        has_substance = words >= 18
        has_keywords = any(
            k in lowered for k in ("because", "cause", "assumption", "limitation", "principle")
        )
        score = round((0.6 if has_substance else 0.3) + (0.4 if has_keywords else 0.1), 2)
        if not has_keywords:
            gaps.append(f"{submission.subject}_causal_rigor")
        feedback = (
            "Clear conceptual synthesis."
            if score >= 0.7
            else "Expand on causal mechanisms and explicit assumptions."
        )
    else:
        words = len(answer.split())
        has_math_terms = any(
            k in lowered for k in ("boundary", "variable", "limit", "rate", "proportional", "unit")
        )
        score = round((0.5 if words >= 10 else 0.25) + (0.5 if has_math_terms else 0.15), 2)
        if not has_math_terms:
            gaps.append(f"{submission.subject}_boundary_analysis")
        feedback = (
            "Strong structural explanation."
            if score >= 0.7
            else "Specify exact variables, units, and boundary behavior."
        )

    assessment_id = str(uuid4())
    result_ref = AssessmentResultRef(
        assessment_id=assessment_id,
        topic=submission.topic,
        format=submission.format,
        score=score,
        max_score=max_score,
        completed_at=datetime.now(UTC).isoformat(),
    )
    updated_profile = await record_assessment_result(
        session,
        user_id=user_id,
        subject=submission.subject,
        result_ref=result_ref,
        new_gaps=gaps,
    )
    await session.commit()

    return AssessmentEvaluationResult(
        assessment_id=assessment_id,
        question_id=submission.question_id,
        score=score,
        max_score=max_score,
        passed=score >= 0.6,
        feedback=feedback,
        identified_gaps=gaps,
        updated_profile=updated_profile,
    )
