"""Attachment upload, magic-byte validation, and access-controlled retrieval endpoints."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from apollon_schemas import AttachmentMetadata
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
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


def _validate_filename_safe(filename: str | None) -> tuple[str, str]:
    raw = (filename or "attachment.bin").strip()
    if not raw or "\x00" in raw or ".." in raw or "/" in raw or "\\" in raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid filename: path traversal or control characters prohibited.",
        )
    safe_name = Path(raw).name
    ext = Path(safe_name).suffix.lower()
    return safe_name, ext


def _validate_magic_bytes(mime: str, payload: bytes) -> None:
    if mime == "image/png" and not payload.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File signature does not match image/png.",
        )
    if mime in ("image/jpeg", "image/jpg") and not payload.startswith(b"\xff\xd8\xff"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File signature does not match image/jpeg.",
        )
    if mime == "image/webp" and not (payload[:4] == b"RIFF" and payload[8:12] == b"WEBP"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File signature does not match image/webp.",
        )
    if mime == "application/pdf" and not payload.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File signature does not match application/pdf.",
        )
    if mime == "audio/wav" and not (payload[:4] == b"RIFF" and payload[8:12] == b"WAVE"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File signature does not match audio/wav.",
        )
    if mime in ("text/plain", "text/markdown", "text/csv", "application/json"):
        if b"\x00" in payload:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Binary null bytes are not allowed in text documents.",
            )
        try:
            decoded = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Text document must be valid UTF-8.",
            ) from exc
        lowered = decoded.lower()
        if any(marker in lowered for marker in ("<script", "<!doctype html", "<html", "<svg")):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Active HTML or script markup is not allowed in uploaded documents.",
            )
        if mime == "application/json":
            try:
                json.loads(decoded)
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Uploaded JSON document is malformed.",
                ) from exc


@router.post("/upload", response_model=AttachmentMetadata, status_code=status.HTTP_201_CREATED)
async def upload_asset(
    session: DbSessionDep,
    user: ActiveUserDep,
    file: Annotated[UploadFile, File(...)],
) -> AttachmentMetadata:
    """Validate extension, MIME type, magic bytes, and size before storing an attachment."""
    raw_name, ext = _validate_filename_safe(file.filename)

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

    _validate_magic_bytes(mime, payload)

    asset_id = str(uuid4())
    storage_key = f"{asset_id}{ext or '.bin'}"
    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    target_path = (UPLOAD_ROOT / storage_key).resolve()
    if not str(target_path).startswith(str(UPLOAD_ROOT.resolve())):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Unsafe upload storage path."
        )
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


@router.get("/{asset_id}", response_model=AttachmentMetadata)
async def get_asset_metadata(
    asset_id: str,
    session: DbSessionDep,
    user: ActiveUserDep,
) -> AttachmentMetadata:
    """Return metadata for an owned uploaded attachment (enforces owner isolation)."""
    asset = await session.scalar(select(Asset).where(Asset.id == asset_id))
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found.")
    if asset.owner_user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this attachment.",
        )
    orig_name = (asset.metadata_json or {}).get("original_filename", asset.storage_key)
    return AttachmentMetadata(
        asset_id=asset.id,
        filename=str(orig_name),
        mime_type=asset.mime_type,
        byte_size=asset.byte_size,
        kind=asset.kind,  # type: ignore[arg-type]
    )
