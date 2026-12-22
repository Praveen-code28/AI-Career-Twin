"""Resume document ingestion (PDF / DOCX / text)."""

from __future__ import annotations

import base64
import binascii
import io
from pathlib import PurePath

from pydantic import BaseModel

from app.exceptions import UnsupportedDocumentError, ValidationFailure
from app.models.tools import ParsedDocument
from app.services.text import normalise_text
from app.tools.base import BaseTool, ToolContext

_TEXT_EXTENSIONS = {".txt", ".md", ".markdown", ".text", ".rtf"}
_SUPPORTED = {".pdf", ".docx"} | _TEXT_EXTENSIONS


class ResumeSource(BaseModel):
    """Either raw text or base64-encoded file bytes."""

    text: str | None = None
    filename: str | None = None
    content_type: str | None = None
    content_base64: str | None = None


class ResumeParserTool(BaseTool):
    name = "resume_parser"
    description = "Extract clean text from PDF, DOCX, markdown or plain-text resumes."
    tags = frozenset({"ingestion", "resume"})
    input_model = ResumeSource

    def should_run(self, context: ToolContext) -> tuple[bool, str | None]:
        if context.get("text") or context.get("content_base64"):
            return True, None
        return False, "no resume text or file content supplied"

    def build_input(self, context: ToolContext) -> ResumeSource:
        return ResumeSource(
            text=context.get("text"),
            filename=context.get("filename"),
            content_type=context.get("content_type"),
            content_base64=context.get("content_base64"),
        )

    async def run(self, payload: ResumeSource) -> ParsedDocument:
        if payload.text and payload.text.strip():
            text = normalise_text(payload.text)
            source_type = _source_type_from_name(payload.filename, payload.content_type)
            return _document(text, source_type, payload.filename, warnings=[])

        if not payload.content_base64:
            raise ValidationFailure("A resume file or resume text is required.")

        try:
            raw = base64.b64decode(payload.content_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValidationFailure("The uploaded file could not be decoded.") from exc

        if not raw:
            raise ValidationFailure("The uploaded file is empty.")

        extension = PurePath(payload.filename or "").suffix.lower()
        if not extension:
            extension = _extension_from_content_type(payload.content_type)

        if extension == ".pdf":
            return self._parse_pdf(raw, payload.filename)
        if extension == ".docx":
            return self._parse_docx(raw, payload.filename)
        if extension in _TEXT_EXTENSIONS:
            return self._parse_text(raw, extension, payload.filename)
        if extension == ".doc":
            raise UnsupportedDocumentError(
                "Legacy .doc files are not supported. Save the resume as .docx or .pdf.",
                details={"filename": payload.filename},
            )
        raise UnsupportedDocumentError(
            f"Unsupported resume format '{extension or 'unknown'}'. Use PDF, DOCX, MD or TXT.",
            details={"filename": payload.filename, "supported": sorted(_SUPPORTED)},
        )

    # -- parsers ------------------------------------------------------------
    def _parse_pdf(self, raw: bytes, filename: str | None) -> ParsedDocument:
        pages, extractor = _extract_pdf_pages(raw)
        text = normalise_text("\n".join(pages))
        warnings: list[str] = []
        if len(text.split()) < 25:
            warnings.append("Very little text was extracted; the PDF may be image-based (scanned).")
        if extractor == "pypdf":
            warnings.append("PyMuPDF was unavailable; fell back to pypdf for PDF extraction.")
        return _document(text, "pdf", filename, page_count=len(pages), warnings=warnings)

    def _parse_docx(self, raw: bytes, filename: str | None) -> ParsedDocument:
        try:
            import docx
        except ImportError as exc:  # pragma: no cover - dependency is declared
            raise ValidationFailure("DOCX parsing requires the 'python-docx' package.") from exc

        try:
            document = docx.Document(io.BytesIO(raw))
            parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
            for table in document.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        parts.append(" | ".join(dict.fromkeys(cells)))
        except Exception as exc:
            raise ValidationFailure("The DOCX file could not be read.", details={"reason": str(exc)[:200]}) from exc

        text = normalise_text("\n".join(parts))
        if not text:
            raise ValidationFailure("No text could be extracted from the DOCX file.")
        return _document(text, "docx", filename, warnings=[])

    def _parse_text(self, raw: bytes, extension: str, filename: str | None) -> ParsedDocument:
        text = _decode_bytes(raw)
        source_type = "markdown" if extension in {".md", ".markdown"} else "text"
        return _document(normalise_text(text), source_type, filename, warnings=[])


def _extract_pdf_pages(raw: bytes) -> tuple[list[str], str]:
    """Extract per-page text, preferring PyMuPDF and falling back to pypdf."""
    try:
        import pymupdf  # type: ignore[import-not-found]
    except ImportError:
        try:
            import fitz as pymupdf  # type: ignore[import-not-found,no-redef]
        except ImportError:
            return _extract_pdf_pages_pypdf(raw), "pypdf"

    try:
        document = pymupdf.open(stream=raw, filetype="pdf")
        try:
            if getattr(document, "needs_pass", False) and not document.authenticate(""):
                raise ValidationFailure("The PDF is password protected.")
            pages = [page.get_text() or "" for page in document]  # type: ignore[attr-defined]
        finally:
            document.close()
    except ValidationFailure:
        raise
    except Exception as exc:  # pragma: no cover - depends on the file supplied
        raise ValidationFailure(
            "The PDF could not be read. It may be corrupted or scanned.",
            details={"reason": str(exc)[:200]},
        ) from exc
    return pages, "pymupdf"


def _extract_pdf_pages_pypdf(raw: bytes) -> list[str]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise ValidationFailure("PDF parsing requires PyMuPDF or the 'pypdf' package.") from exc

    try:
        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise ValidationFailure("The PDF is password protected.") from exc
        return [page.extract_text() or "" for page in reader.pages]
    except ValidationFailure:
        raise
    except Exception as exc:
        raise ValidationFailure(
            "The PDF could not be read. It may be corrupted or scanned.",
            details={"reason": str(exc)[:200]},
        ) from exc


def _decode_bytes(raw: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "cp1252", "latin-1"):
        try:
            decoded = raw.decode(encoding)
            if decoded.count("\ufffd") <= max(2, len(decoded) // 1000):
                return decoded
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _document(
    text: str,
    source_type: str,
    filename: str | None,
    *,
    page_count: int | None = None,
    warnings: list[str] | None = None,
) -> ParsedDocument:
    words = len(text.split())
    if words < 20:
        raise ValidationFailure(
            "The document contains too little readable text to analyse.",
            details={"word_count": words},
        )
    return ParsedDocument(
        text=text,
        source_type=source_type,
        filename=filename,
        word_count=words,
        page_count=page_count,
        warnings=warnings or [],
    )


def _source_type_from_name(filename: str | None, content_type: str | None) -> str:
    extension = PurePath(filename or "").suffix.lower()
    if extension == ".pdf":
        return "pdf"
    if extension == ".docx":
        return "docx"
    if extension in {".md", ".markdown"}:
        return "markdown"
    if content_type and "pdf" in content_type:
        return "pdf"
    return "text"


def _extension_from_content_type(content_type: str | None) -> str:
    if not content_type:
        return ""
    lowered = content_type.lower()
    if "pdf" in lowered:
        return ".pdf"
    if "wordprocessingml" in lowered or "docx" in lowered:
        return ".docx"
    if "markdown" in lowered:
        return ".md"
    if lowered.startswith("text/"):
        return ".txt"
    return ""


__all__ = ["ResumeParserTool", "ResumeSource"]
