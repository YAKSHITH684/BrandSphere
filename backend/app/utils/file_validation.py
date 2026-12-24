import uuid
from pathlib import Path
from typing import Set, Tuple

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

MEDIA_ALLOWED_EXTENSIONS: Set[str] = {".png", ".jpg", ".jpeg", ".webp", ".pdf", ".docx", ".txt"}
KNOWLEDGE_ALLOWED_EXTENSIONS: Set[str] = {".pdf", ".docx", ".txt"}

MIME_BY_EXT = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


def _validate_magic_bytes(ext: str, content: bytes) -> bool:
    if not content:
        return False
    if ext == ".png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in (".jpg", ".jpeg"):
        return content.startswith(b"\xff\xd8\xff")
    if ext == ".webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if ext == ".pdf":
        return content.startswith(b"%PDF")
    if ext == ".docx":
        return content.startswith(b"PK\x03\x04")
    if ext == ".txt":
        # Reject obvious binary payloads with NUL bytes
        return b"\x00" not in content[:2048]
    return False


async def validate_and_save_upload(
    file: UploadFile,
    allowed_extensions: Set[str],
    subdir: str,
) -> Tuple[str, str, str, str, int, Path]:
    """Validate uploaded file extension, size, and magic bytes; store under UUID filename."""
    settings = get_settings()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    original_name = Path(file.filename or "upload").name
    ext = Path(original_name).suffix.lower()
    if ext not in allowed_extensions:
        allowed_list = ", ".join(sorted(e.lstrip(".").upper() for e in allowed_extensions))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Allowed: {allowed_list}.",
        )

    content = await file.read(max_bytes + 1)
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    if not _validate_magic_bytes(ext, content):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File contents do not match the declared {ext.lstrip('.').upper()} format.",
        )

    target_dir = (settings.storage_path / subdir).resolve()
    storage_root = settings.storage_path.resolve()
    if storage_root not in target_dir.parents and target_dir != storage_root:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage path.")
    target_dir.mkdir(parents=True, exist_ok=True)

    stored_name = f"{uuid.uuid4().hex}{ext}"
    full_path = target_dir / stored_name
    full_path.write_bytes(content)

    mime_type = MIME_BY_EXT.get(ext, "application/octet-stream")
    return original_name[:260], stored_name, mime_type, ext.lstrip("."), len(content), full_path


def safe_resolve_stored_file(subdir: str, stored_filename: str) -> Path:
    """Safely resolve a stored filename inside STORAGE_DIR preventing traversal."""
    settings = get_settings()
    base = (settings.storage_path / subdir).resolve()
    candidate = (base / Path(stored_filename).name).resolve()
    if base not in candidate.parents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file path.")
    return candidate
