"""Authentication endpoints: register, login, and current-user profile."""

from __future__ import annotations

from typing import Annotated
from uuid import uuid4

from apollon_schemas import (
    AuthTokenResponse,
    AuthUserSummary,
    LoginRequest,
    RegisterRequest,
    SocialPrivacySettings,
)
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    get_authenticated_user,
    hash_password,
    verify_password,
)
from app.db.models import Profile, User
from app.db.session import get_db_session

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUserDep = Annotated[User, Depends(get_authenticated_user)]


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, session: DbSessionDep) -> AuthTokenResponse:
    """Register a new real user account (no fake users are ever seeded)."""
    uname = payload.username.strip()
    email = payload.email.strip().lower()
    if uname.lower() == "local_student":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username reserved.")

    existing = await session.scalar(
        select(User).where(or_(User.username == uname, User.email == email))
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already registered.",
        )

    user_id = str(uuid4())
    user = User(
        id=user_id,
        username=uname,
        email=email,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    profile = Profile(
        user_id=user_id,
        display_name=payload.display_name.strip(),
        bio="",
        description="",
        academic_status=payload.academic_status.strip(),
        educational_interests=[],
        research_interests=[],
        privacy_settings=SocialPrivacySettings().model_dump(),
        followers_count=0,
        following_count=0,
    )
    # Commit the user row first: Profile has an enforced FK to users on
    # PostgreSQL, and a single flush is not guaranteed to order the inserts.
    session.add(user)
    await session.commit()
    session.add(profile)
    await session.commit()

    token = create_access_token(user_id=user.id, username=user.username)
    return AuthTokenResponse(
        access_token=token,
        user=AuthUserSummary(
            id=user.id,
            username=user.username,
            email=user.email,
            display_name=profile.display_name,
        ),
    )


@router.post("/login", response_model=AuthTokenResponse)
async def login(payload: LoginRequest, session: DbSessionDep) -> AuthTokenResponse:
    """Authenticate an existing account by username or email."""
    ident = payload.username_or_email.strip()
    user = await session.scalar(
        select(User).where(
            or_(User.username == ident, User.email == ident.lower()),
            User.id != "local-student",
        )
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )
    profile = await session.scalar(select(Profile).where(Profile.user_id == user.id))
    display_name = profile.display_name if profile else user.username

    token = create_access_token(user_id=user.id, username=user.username)
    return AuthTokenResponse(
        access_token=token,
        user=AuthUserSummary(
            id=user.id,
            username=user.username,
            email=user.email,
            display_name=display_name,
        ),
    )


@router.get("/me", response_model=AuthUserSummary)
async def get_me(user: CurrentUserDep, session: DbSessionDep) -> AuthUserSummary:
    """Return the authenticated user summary."""
    profile = await session.scalar(select(Profile).where(Profile.user_id == user.id))
    return AuthUserSummary(
        id=user.id,
        username=user.username,
        email=user.email,
        display_name=profile.display_name if profile else user.username,
    )
