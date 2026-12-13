"""Document ingestion: PDF (PyMuPDF), DOCX and plain text."""

from __future__ import annotations

import base64
import io

import pytest
from app.exceptions import UnsupportedDocumentError, ValidationFailure
from app.tools.resume_parser import ResumeParserTool, ResumeSource

RESUME_LINES = [
    "Ada Lovelace",
    "Senior Backend Engineer",
    "SUMMARY",
    "Backend engineer with six years building reliable Python services,",
    "data platforms and production APIs for high traffic systems.",
    "EXPERIENCE",
    "Acme - Senior Backend Engineer",
    "Cut p95 latency by 45 percent for two million requests per day.",
    "Led a four engineer team migrating billing to PostgreSQL.",
    "SKILLS",
    "Python FastAPI PostgreSQL AWS Docker Git Kubernetes",
]


def _pdf_bytes() -> bytes:
    import pymupdf

    document = pymupdf.open()
    page = document.new_page()
    y = 72
    for line in RESUME_LINES:
        page.insert_text((72, y), line)
        y += 18
    raw = document.tobytes()
    document.close()
    return raw


def _docx_bytes() -> bytes:
    import docx

    document = docx.Document()
    for line in RESUME_LINES:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("filename", "content_type", "builder", "source_type"),
    [
        ("resume.pdf", "application/pdf", _pdf_bytes, "pdf"),
        (
            "resume.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            _docx_bytes,
            "docx",
        ),
    ],
)
async def test_binary_documents_are_parsed(filename, content_type, builder, source_type) -> None:
    raw = builder()
    parsed = await ResumeParserTool().run(
        ResumeSource(
            filename=filename,
            content_type=content_type,
            content_base64=base64.b64encode(raw).decode("ascii"),
        )
    )
    assert parsed.source_type == source_type
    assert "Ada Lovelace" in parsed.text
    assert parsed.word_count >= 20


async def test_plain_text_and_markdown_are_parsed() -> None:
    tool = ResumeParserTool()
    text = "\n".join(RESUME_LINES)

    plain = await tool.run(ResumeSource(text=text, filename="resume.txt"))
    assert plain.source_type == "text"
    assert "PostgreSQL" in plain.text

    markdown = await tool.run(ResumeSource(text=f"# Resume\n\n{text}", filename="resume.md"))
    assert markdown.source_type == "markdown"


async def test_legacy_doc_is_rejected() -> None:
    with pytest.raises(UnsupportedDocumentError):
        await ResumeParserTool().run(
            ResumeSource(
                filename="resume.doc",
                content_type="application/msword",
                content_base64=base64.b64encode(b"legacy").decode("ascii"),
            )
        )


async def test_empty_document_is_rejected() -> None:
    with pytest.raises(ValidationFailure):
        await ResumeParserTool().run(
            ResumeSource(
                filename="empty.txt",
                content_base64=base64.b64encode(b"").decode("ascii"),
            )
        )
