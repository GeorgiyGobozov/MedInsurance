"""Local document storage for claim attachments."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import FileTooLargeError, FileValidationError, NotFoundError
from app.models.claim import Claim, ClaimFile
from app.models.user import User

ALLOWED_CONTENT_TYPES: dict[str, str] = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}

ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".pdf", ".jpg", ".jpeg", ".png"})


def _storage_root() -> Path:
    """Return the absolute upload directory, creating it when needed."""
    root = Path(settings.upload_dir)
    if not root.is_absolute():
        root = Path.cwd() / root
    root.mkdir(parents=True, exist_ok=True)
    return root


def _validate(name: str, content_type: str | None, size: int) -> str:
    """Validate extension, MIME type and size, returning the normalised extension."""
    extension = Path(name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise FileValidationError("Допустимы только PDF, JPG и PNG")
    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        raise FileValidationError("Неподдерживаемый тип файла")
    if size <= 0:
        raise FileValidationError("Файл пуст")
    if size > settings.max_upload_size_mb * 1024 * 1024:
        raise FileTooLargeError(f"Файл больше {settings.max_upload_size_mb} МБ")
    return ".jpg" if extension == ".jpeg" else extension


def save_claim_file(
    db: Session,
    claim: Claim,
    user: User,
    *,
    original_name: str,
    content_type: str | None,
    data: bytes,
) -> ClaimFile:
    """Persist an uploaded document on disk and register it in the claim.

    Args:
        db: Database session.
        claim: Related claim.
        user: Uploading user.
        original_name: Name provided by the client.
        content_type: MIME type provided by the client.
        data: File bytes.

    Returns:
        Persisted file record.
    """
    extension = _validate(original_name, content_type, len(data))
    claim_dir = _storage_root() / f"claim-{claim.id}"
    claim_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid4().hex}{extension}"
    target = claim_dir / stored_name
    target.write_bytes(data)

    record = ClaimFile(
        claim_id=claim.id,
        original_name=Path(original_name).name[:255] or f"document{extension}",
        stored_path=str(target.relative_to(_storage_root()).as_posix()),
        content_type=content_type or "application/octet-stream",
        size_bytes=len(data),
        uploaded_by_id=user.id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_file(db: Session, claim: Claim, file_id: int) -> ClaimFile:
    """Return a file record belonging to the claim.

    Raises:
        NotFoundError: If the file does not exist or belongs to another claim.
    """
    record = db.get(ClaimFile, file_id)
    if record is None or record.claim_id != claim.id:
        raise NotFoundError("Документ не найден")
    return record


def resolve_path(record: ClaimFile) -> Path:
    """Return the absolute path of a stored file, checking that it still exists."""
    path = _storage_root() / record.stored_path
    if not path.is_file():
        raise NotFoundError("Файл документа отсутствует в хранилище")
    return path


def delete_file(db: Session, claim: Claim, record: ClaimFile) -> None:
    """Remove a document from disk and from the claim."""
    path = _storage_root() / record.stored_path
    path.unlink(missing_ok=True)
    db.delete(record)
    db.commit()
