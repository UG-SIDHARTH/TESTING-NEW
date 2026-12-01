"""Local workspace bootstrap helper (replaced by full JWT auth in Phase 6)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Profile, User

LOCAL_STUDENT_ID = "local-student"


async def ensure_local_student(session: AsyncSession) -> User:
    """Idempotently ensure the local student user record exists for pre-auth dev."""
    existing = await session.scalar(select(User).where(User.id == LOCAL_STUDENT_ID))
    if existing is not None:
        return existing

    user = User(
        id=LOCAL_STUDENT_ID,
        username="local_student",
        email="student@apollon.local",
        password_hash="local-dev-placeholder",
        is_active=True,
    )
    profile = Profile(
        user_id=LOCAL_STUDENT_ID,
        display_name="Local Student",
        bio="",
        description="",
        academic_status="Engineering & Science Student",
    )
    # Commit the user row first: Profile has an enforced FK to users on
    # PostgreSQL, and a single flush is not guaranteed to order the inserts.
    session.add(user)
    await session.commit()
    session.add(profile)
    await session.commit()
    await session.refresh(user)
    return user
