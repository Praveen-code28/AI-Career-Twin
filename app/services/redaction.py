"""Redaction helpers for minimising personal data before cloud submission.

This is defence-in-depth, not a guarantee of anonymity. It removes the most
obvious direct identifiers (email addresses and phone numbers) so a cloud call
carries the professional content without gratuitous contact data. Free-text
names and addresses cannot be reliably detected without an NER model, so the
user-facing consent gate remains the primary control.
"""

from __future__ import annotations

import re

_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
# International-ish phone numbers: optional +, 8-15 digits with separators.
_PHONE = re.compile(r"(?<!\w)(\+?\d[\d\s().-]{6,}\d)(?!\w)")
_LINKEDIN = re.compile(r"https?://(?:www\.)?linkedin\.com/\S+", re.IGNORECASE)


def redact_personal(text: str) -> str:
    """Mask direct contact identifiers while preserving professional content."""
    if not text:
        return text
    text = _EMAIL.sub("[email redacted]", text)
    text = _LINKEDIN.sub("[profile link redacted]", text)
    text = _PHONE.sub(_mask_phone, text)
    return text


def _mask_phone(match: re.Match[str]) -> str:
    digits = re.sub(r"\D", "", match.group(1))
    # Avoid mangling years, scores and short numeric tokens.
    if len(digits) < 8:
        return match.group(0)
    return "[phone redacted]"


__all__ = ["redact_personal"]
