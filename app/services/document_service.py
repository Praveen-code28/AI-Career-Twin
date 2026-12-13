"""Upload validation for resume documents.

Text extraction itself lives in the ``resume_parser`` tool (which supports PDF,
DOCX, TXT and Markdown). This service owns the security-relevant checks that
must happen *before* a document reaches any parser or model: extension and
content-type allow-listing, and the size ceiling.
"""

from __future__ import annotations

from pathlib import Path

from app.exceptions import DocumentTooLargeError, UnsupportedDocumentError

_SUPPORTED_EXTENSIONS = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".markdown": "text/markdown",
}


class DocumentService:
    def __init__(self, max_bytes: int) -> None:
        self.max_bytes = max_bytes

    def validate(self, *, filename: str | None, content_type: str | None, size: int) -> str:
        """Return the canonical content type or raise a domain error."""
        if size <= 0:
            raise UnsupportedDocumentError("The uploaded file is empty.")
        if size > self.max_bytes:
            raise DocumentTooLargeError(
                f"Resume exceeds the {self.max_bytes // (1024 * 1024)} MB limit.",
                details={"size_bytes": size, "max_bytes": self.max_bytes},
            )
        suffix = Path(filename or "").suffix.lower()
        if suffix not in _SUPPORTED_EXTENSIONS:
            raise UnsupportedDocumentError(
                "Only PDF, DOCX, TXT and Markdown resumes are supported.",
                details={"filename": filename, "allowed": sorted(_SUPPORTED_EXTENSIONS)},
            )
        allowed = _SUPPORTED_EXTENSIONS[suffix]
        # Browsers sometimes send a generic type; the extension is authoritative.
        return allowed if not content_type or content_type == "application/octet-stream" else content_type

    @staticmethod
    def kind_for(filename: str | None) -> str:
        suffix = Path(filename or "").suffix.lower()
        return {"pdf": "pdf", "docx": "docx"}.get(suffix.lstrip("."), "text")


__all__ = ["DocumentService"]
