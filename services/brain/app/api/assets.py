"""Attachment upload and validation endpoints."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from apollon_schemas import AttachmentMetadata
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_active_or_local_user
from app.db.models import Asset, User
from app.db.session import get_db_session

router = APIRouter(prefix="/api/v1/assets", tags=["assets"])
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]
ActiveUserDep = Annotated[User, Depends(get_active_or_local_user)]

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "var" / "uploads"

ALLOWED_MIME_TO_KIND: dict[str, str] = {
    "image/jpeg": "upload_image",
    "image/jpg": "upload_image",
    "image/png": "upload_image",
    "image/webp": "upload_image",
    "image/heic": "upload_image",
    "application/pdf": "upload_doc",
    "text/plain": "upload_doc",
    "text/markdown": "upload_doc",
    "text/csv": "upload_doc",
    "application/json": "upload_doc",
    "audio/webm": "audio",
    "audio/mp4": "audio",
    "audio/m4a": "audio",
    "audio/mpeg": "audio",
    "audio/wav": "audio",
}

ALLOWED_EXT_FALLBACK: dict[str, str] = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".csv": "text/csv",
    ".json": "application/json",
    ".m4a": "audio/m4a",
    ".webm": "audio/webm",
    ".wav": "audio/wav",
}


@router.post("/upload", response_model=AttachmentMetadata, status_code=status.HTTP_201_CREATED)
async def upload_asset(
    session: DbSessionDep,
    user: ActiveUserDep,
    file: Annotated[UploadFile, File(...)],
) -> AttachmentMetadata:
    """Validate, hash, store, and register an uploaded academic attachment."""
    raw_name = Path(file.filename or "attachment.bin").name
    ext = Path(raw_name).suffix.lower()

    mime = (file.content_type or "").split(";")[0].strip().lower()
    if mime not in ALLOWED_MIME_TO_KIND and ext in ALLOWED_EXT_FALLBACK:
        mime = ALLOWED_EXT_FALLBACK[ext]

    if mime not in ALLOWED_MIME_TO_KIND:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported attachment type '{mime or ext or 'unknown'}'.",
        )

    payload = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(payload) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Attachment exceeds the 15 MB size limit.",
        )

    asset_id = str(uuid4())
    storage_key = f"{asset_id}{ext or '.bin'}"
    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    target_path = UPLOAD_ROOT / storage_key
    target_path.write_bytes(payload)

    sha256 = hashlib.sha256(payload).hexdigest()
    kind = ALLOWED_MIME_TO_KIND[mime]

    asset = Asset(
        id=asset_id,
        owner_user_id=user.id,
        conversation_id=None,
        kind=kind,
        storage_backend="local",
        storage_key=storage_key,
        mime_type=mime,
        byte_size=len(payload),
        sha256=sha256,
        metadata_json={"original_filename": raw_name},
    )
    session.add(asset)
    await session.commit()

    return AttachmentMetadata(
        asset_id=asset.id,
        filename=raw_name,
        mime_type=mime,
        byte_size=len(payload),
        kind=kind,  # type: ignore[arg-type]
    )
