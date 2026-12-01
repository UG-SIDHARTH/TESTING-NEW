"""Subject-isolated Student Cognitive Profile persistence and evolution."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from apollon_schemas import (
    AssessmentResultRef,
    CognitiveProfile,
    CompletedLessonRef,
    KnowledgeGap,
    KnowledgeLevel,
    MathematicalReadiness,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CognitiveProfileRecord


def _default_profile(user_id: str, subject: str) -> CognitiveProfile:
    return CognitiveProfile(
        profile_id=str(uuid4()),
        user_id=user_id,
        subject=subject,
        current_knowledge_level="foundational",
        confidence_score=0.2,
        mastered_concepts=[],
        missing_prerequisites=[],
        exact_knowledge_gaps=[],
        mathematical_readiness=MathematicalReadiness(),
        previously_completed_lessons=[],
        assessment_results=[],
        preferred_explanation_depth="balanced",
        updated_at=datetime.now(UTC).isoformat(),
    )


async def get_or_create_cognitive_profile(
    session: AsyncSession,
    user_id: str,
    subject: str,
) -> CognitiveProfile:
    """Retrieve or initialize a subject-specific cognitive profile."""
    rec = await session.scalar(
        select(CognitiveProfileRecord).where(
            CognitiveProfileRecord.user_id == user_id,
            CognitiveProfileRecord.subject == subject,
        )
    )
    if rec is not None:
        return CognitiveProfile.model_validate(rec.profile_json)

    profile = _default_profile(user_id, subject)
    rec = CognitiveProfileRecord(
        id=profile.profile_id,
        user_id=user_id,
        subject=subject,
        profile_json=profile.model_dump(),
    )
    session.add(rec)
    await session.flush()
    return profile


async def save_cognitive_profile(
    session: AsyncSession,
    profile: CognitiveProfile,
) -> CognitiveProfile:
    """Validate and persist a CognitiveProfile."""
    validated = CognitiveProfile.model_validate(
        {**profile.model_dump(), "updated_at": datetime.now(UTC).isoformat()}
    )
    rec = await session.scalar(
        select(CognitiveProfileRecord).where(
            CognitiveProfileRecord.user_id == validated.user_id,
            CognitiveProfileRecord.subject == validated.subject,
        )
    )
    if rec is None:
        rec = CognitiveProfileRecord(
            id=validated.profile_id,
            user_id=validated.user_id,
            subject=validated.subject,
            profile_json=validated.model_dump(),
        )
        session.add(rec)
    else:
        rec.profile_json = validated.model_dump()
    await session.flush()
    return validated


async def update_profile_from_diagnostic(
    session: AsyncSession,
    *,
    user_id: str,
    subject: str,
    determined_level: KnowledgeLevel,
    mastered_signals: list[str],
    identified_gaps: list[str],
) -> CognitiveProfile:
    """Update a subject's cognitive profile after diagnostic evaluation."""
    profile = await get_or_create_cognitive_profile(session, user_id, subject)

    existing_mastered = set(profile.mastered_concepts)
    for item in mastered_signals:
        if item and item not in existing_mastered:
            profile.mastered_concepts.append(item)
            existing_mastered.add(item)

    existing_gap_topics = {g.topic for g in profile.exact_knowledge_gaps}
    now_iso = datetime.now(UTC).isoformat()
    for gap in identified_gaps:
        if gap and gap not in existing_gap_topics:
            profile.exact_knowledge_gaps.append(
                KnowledgeGap(
                    topic=gap,
                    description=f"Identified during diagnostic interview: {gap}",
                    severity="medium",
                    detected_at=now_iso,
                )
            )
            if gap not in profile.missing_prerequisites:
                profile.missing_prerequisites.append(gap)
            existing_gap_topics.add(gap)

    profile.current_knowledge_level = determined_level
    depth_map = {
        "foundational": "intuitive",
        "developing": "balanced",
        "intermediate": "balanced",
        "university": "rigorous",
        "advanced_research": "research",
    }
    profile.preferred_explanation_depth = depth_map[determined_level]  # type: ignore[assignment]
    profile.confidence_score = min(0.95, max(0.35, 0.4 + 0.1 * len(profile.mastered_concepts)))
    if determined_level in ("university", "advanced_research"):
        profile.mathematical_readiness.calculus = "proficient"
        profile.mathematical_readiness.algebra = "proficient"
    elif determined_level == "intermediate":
        profile.mathematical_readiness.algebra = "proficient"
        profile.mathematical_readiness.calculus = "basic"

    return await save_cognitive_profile(session, profile)


async def record_completed_lesson(
    session: AsyncSession,
    *,
    user_id: str,
    subject: str,
    conversation_id: str,
    topic: str,
) -> CognitiveProfile:
    profile = await get_or_create_cognitive_profile(session, user_id, subject)
    if not any(
        lesson.conversation_id == conversation_id for lesson in profile.previously_completed_lessons
    ):
        profile.previously_completed_lessons.append(
            CompletedLessonRef(
                conversation_id=conversation_id,
                topic=topic,
                completed_at=datetime.now(UTC).isoformat(),
            )
        )
    return await save_cognitive_profile(session, profile)


async def record_assessment_result(
    session: AsyncSession,
    *,
    user_id: str,
    subject: str,
    result_ref: AssessmentResultRef,
    new_gaps: list[str],
) -> CognitiveProfile:
    profile = await get_or_create_cognitive_profile(session, user_id, subject)
    profile.assessment_results.append(result_ref)
    existing_topics = {g.topic for g in profile.exact_knowledge_gaps}
    now_iso = datetime.now(UTC).isoformat()
    for gap in new_gaps:
        if gap and gap not in existing_topics:
            profile.exact_knowledge_gaps.append(
                KnowledgeGap(
                    topic=gap,
                    description=f"Detected in assessment ({result_ref.topic}): {gap}",
                    severity="medium",
                    detected_at=now_iso,
                )
            )
            existing_topics.add(gap)
    return await save_cognitive_profile(session, profile)


async def list_cognitive_profiles(session: AsyncSession, user_id: str) -> list[CognitiveProfile]:
    rows = (
        await session.scalars(
            select(CognitiveProfileRecord)
            .where(CognitiveProfileRecord.user_id == user_id)
            .order_by(CognitiveProfileRecord.updated_at.desc())
        )
    ).all()
    return [CognitiveProfile.model_validate(r.profile_json) for r in rows]


async def delete_cognitive_profile(session: AsyncSession, user_id: str, subject: str) -> bool:
    rec = await session.scalar(
        select(CognitiveProfileRecord).where(
            CognitiveProfileRecord.user_id == user_id,
            CognitiveProfileRecord.subject == subject,
        )
    )
    if rec is None:
        return False
    await session.delete(rec)
    await session.flush()
    return True
