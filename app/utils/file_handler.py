"""Safe file upload and download path utilities."""

import os
import uuid
from flask import current_app
from werkzeug.utils import secure_filename


def allowed_file(filename: str, allowed_extensions: set[str] | None = None) -> bool:
    """Validate file extension against configured allowlist."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    allowed = allowed_extensions or current_app.config.get("ALLOWED_DOCUMENT_EXTENSIONS", set())
    return ext in allowed


def save_uploaded_file(file_storage, subfolder: str, allowed_extensions: set[str] | None = None) -> str | None:
    """Save an uploaded file into uploads/<subfolder> and return its relative path."""
    if not file_storage or not getattr(file_storage, "filename", ""):
        return None
    original = secure_filename(file_storage.filename)
    if not original or not allowed_file(original, allowed_extensions):
        return None

    unique_name = f"{uuid.uuid4().hex[:12]}_{original}"
    upload_root = current_app.config["UPLOAD_FOLDER"]
    target_dir = os.path.join(upload_root, subfolder)
    os.makedirs(target_dir, exist_ok=True)
    full_path = os.path.join(target_dir, unique_name)
    file_storage.save(full_path)
    return f"{subfolder}/{unique_name}"


def resolve_upload_path(relative_path: str) -> str | None:
    """Resolve a stored upload path safely inside UPLOAD_FOLDER against directory traversal."""
    if not relative_path:
        return None
    upload_root = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    candidate = os.path.abspath(os.path.join(upload_root, relative_path))
    if not candidate.startswith(upload_root + os.sep):
        return None
    return candidate if os.path.exists(candidate) else None


def get_file_extension(filename: str | None) -> str:
    """Return lowercase file extension without leading dot, or empty string if absent."""
    if not filename or "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].strip().lower()
