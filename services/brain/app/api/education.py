"""Cognitive profile management and assessment API endpoints."""

from __future__ import annotations

from typing import Annotated

from apollon_schemas import (
    AssessmentEvaluationResult,
    AssessmentQuestion,
    AssessmentSubmissionRequest,
    CognitiveProfile,
)
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.bootstrap import ensure_local_student
from app.db.session import get_db_session
from app.edu.assessment_engine import (
    evaluate_assessment_submission,
    generate_assessment_for_subject,
)
from app.edu.cognitive_profiler import (
    delete_cognitive_profile,
    get_or_create_cognitive_profile,
    list_cognitive_profiles,
)

router = APIRouter(prefix="/api/v1", tags=["education"])
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]


@router.get("/profiles/cognitive", response_model=list[CognitiveProfile])
async def get_all_cognitive_profiles(session: DbSessionDep) -> list[CognitiveProfile]:
    """List all subject-isolated cognitive profiles for the student."""
    user = await ensure_local_student(session)
    return await list_cognitive_profiles(session, user.id)


@router.get("/profiles/cognitive/{subject}", response_model=CognitiveProfile)
async def get_subject_cognitive_profile(
    subject: str,
    session: DbSessionDep,
) -> CognitiveProfile:
    """Fetch or initialize the student's cognitive profile for a single subject."""
    user = await ensure_local_student(session)
    profile = await get_or_create_cognitive_profile(session, user.id, subject)
    await session.commit()
    return profile


@router.delete("/profiles/cognitive/{subject}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subject_cognitive_profile(
    subject: str,
    session: DbSessionDep,
) -> Response:
    """Allow students to delete their learning history for a specific subject."""
    user = await ensure_local_student(session)
    deleted = await delete_cognitive_profile(session, user.id, subject)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No cognitive profile found for subject '{subject}'.",
        )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/assessments/generate", response_model=AssessmentQuestion)
async def generate_assessment(
    subject: str = Query(default="aerospace_engineering", max_length=120),
    topic: str = Query(default="Orbital Mechanics", max_length=200),
) -> AssessmentQuestion:
    """Generate a subject-appropriate assessment prompt."""
    return generate_assessment_for_subject(subject, topic)


@router.post("/assessments/submit", response_model=AssessmentEvaluationResult)
async def submit_assessment(
    payload: AssessmentSubmissionRequest,
    session: DbSessionDep,
) -> AssessmentEvaluationResult:
    """Evaluate a student's assessment answer and update their CognitiveProfile."""
    user = await ensure_local_student(session)
    return await evaluate_assessment_submission(
        session,
        user_id=user.id,
        submission=payload,
    )
