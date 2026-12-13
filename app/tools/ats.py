"""Deterministic ATS scoring.

Everything here is explainable and testable: no model calls, no randomness.
The Resume Intelligence agent receives this analysis as *evidence* and adds
qualitative judgement on top.
"""

from __future__ import annotations

import re
from collections import Counter

from pydantic import BaseModel, Field

from app.models.common import Issue, Severity
from app.models.resume import ATSAnalysis, ATSSubscores
from app.services.text import clamp, percentage, unique_preserving_order
from app.tools.base import BaseTool, ToolContext
from app.tools.roles import role_requirements
from app.tools.taxonomy import demand_for, detect_skills, normalize_skill

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?:(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,4}\)?[\s-]?)\d{3}[\s-]?\d{4})")
_LINKEDIN = re.compile(r"linkedin\.com/[\w/-]+", re.IGNORECASE)
_GITHUB = re.compile(r"github\.com/[\w/-]+", re.IGNORECASE)
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
_QUANTIFIED = re.compile(
    r"(?<![\w.])(?:"
    r"\$[\d,.]+[kmb]?|"
    r"\d[\d,.]*\s?(?:%|percent|x\b|k\b|m\b|bn\b|million\b|billion\b|hours?\b|days?\b|weeks?\b|months?\b|"
    r"years?\b|users?\b|customers?\b|clients?\b|requests?\b|qps\b|rps\b|ms\b|seconds?\b|minutes?\b|"
    r"engineers?\b|people\b|teams?\b|revenue\b|cost\b|latency\b|records?\b|rows?\b|gb\b|tb\b)"
    r")",
    re.IGNORECASE,
)
_BULLET_LINE = re.compile(r"(?m)^\s*(?:[-•*\u2013\u2014]|\d+[.)])\s+\S")
_ALL_CAPS_LINE = re.compile(r"(?m)^[A-Z][A-Z\s&/.-]{6,}$")

_ACTION_VERBS = (
    "led",
    "built",
    "designed",
    "shipped",
    "launched",
    "owned",
    "drove",
    "delivered",
    "improved",
    "reduced",
    "increased",
    "scaled",
    "migrated",
    "automated",
    "optimized",
    "optimised",
    "architected",
    "implemented",
    "developed",
    "created",
    "established",
    "mentored",
    "partnered",
    "streamlined",
    "cut",
    "accelerated",
    "introduced",
)

SECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "summary": re.compile(r"(?im)^\s*(?:professional\s+)?(?:summary|profile|objective|about(?:\s+me)?)\b"),
    "experience": re.compile(
        r"(?im)^\s*(?:(?:work|professional|relevant)\s+)?(?:experience|employment(?:\s+history)?|work\s+history)\b"
    ),
    "education": re.compile(r"(?im)^\s*(?:education|academic\s+background|qualifications?)\b"),
    "skills": re.compile(r"(?im)^\s*(?:(?:technical|core|key)\s+)?(?:skills|competencies|technologies|tech\s+stack)\b"),
    "projects": re.compile(r"(?im)^\s*(?:projects?|portfolio|selected\s+work)\b"),
    "certifications": re.compile(r"(?im)^\s*(?:certifications?|licenses?|awards?)\b"),
}

_GENERIC_STOPWORDS = frozenset(
    [
        "a",
        "an",
        "the",
        "and",
        "or",
        "but",
        "if",
        "then",
        "than",
        "that",
        "this",
        "these",
        "those",
        "to",
        "of",
        "in",
        "on",
        "at",
        "for",
        "with",
        "from",
        "by",
        "as",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "will",
        "would",
        "should",
        "could",
        "can",
        "may",
        "might",
        "must",
        "have",
        "has",
        "had",
        "do",
        "does",
        "did",
        "not",
        "no",
        "yes",
        "you",
        "your",
        "our",
        "we",
        "us",
        "they",
        "them",
        "their",
        "there",
        "here",
        "about",
        "into",
        "over",
        "under",
        "across",
        "between",
        "within",
        "without",
        "through",
        "during",
        "before",
        "after",
        "more",
        "most",
        "less",
        "least",
        "very",
        "much",
        "many",
        "any",
        "all",
        "each",
        "other",
        "such",
        "only",
        "own",
        "same",
        "so",
        "just",
        "role",
        "roles",
        "job",
        "jobs",
        "work",
        "working",
        "works",
        "team",
        "teams",
        "company",
        "companies",
        "candidate",
        "candidates",
        "experience",
        "experiences",
        "year",
        "years",
        "month",
        "months",
        "day",
        "days",
        "plus",
        "etc",
        "using",
        "used",
        "use",
        "build",
        "builds",
        "building",
        "strong",
        "good",
        "great",
        "excellent",
        "ability",
        "able",
        "skills",
        "skill",
        "knowledge",
        "understanding",
        "including",
        "include",
        "includes",
        "preferred",
        "required",
        "requirements",
        "responsibilities",
        "responsibility",
        "you'll",
        "we're",
        "who",
        "what",
        "when",
        "where",
        "which",
        "how",
        "why",
    ]
)


class ATSInput(BaseModel):
    text: str
    target_role: str | None = None
    job_description: str | None = None
    detected_skills: list[str] = Field(default_factory=list)


class ATSScorerTool(BaseTool):
    name = "ats_scorer"
    description = (
        "Compute an explainable ATS score: keyword coverage, section structure, "
        "impact language, formatting risks and readability."
    )
    tags = frozenset({"resume", "analysis", "scoring"})
    input_model = ATSInput

    def build_input(self, context: ToolContext) -> ATSInput:
        return ATSInput(
            text=str(context.require("text")),
            target_role=context.get("target_role"),
            job_description=context.get("job_description"),
            detected_skills=[str(skill) for skill in (context.get("detected_skills") or [])],
        )

    async def run(self, payload: ATSInput) -> ATSAnalysis:
        return score_resume(
            payload.text,
            target_role=payload.target_role,
            job_description=payload.job_description,
            detected_skills=payload.detected_skills,
        )


def score_resume(
    text: str,
    *,
    target_role: str | None = None,
    job_description: str | None = None,
    detected_skills: list[str] | None = None,
) -> ATSAnalysis:
    text = text or ""
    lowered = text.lower()
    words = text.split()
    word_count = len(words)
    bullets = _BULLET_LINE.findall(text)
    bullet_count = len(bullets) or _fallback_bullet_count(text)

    sections = {name: bool(pattern.search(text)) for name, pattern in SECTION_PATTERNS.items()}
    issues: list[Issue] = []

    # --- keyword coverage --------------------------------------------------
    keywords, source = _target_keywords(target_role, job_description)
    canonical_skills = {normalize_skill(skill) or skill for skill in (detected_skills or [])}
    canonical_skills.update(str(item["name"]) for item in detect_skills(text, max_skills=40))

    if keywords:
        matched_raw = [kw for kw in keywords if _keyword_present(lowered, kw)]
        missing_raw = [kw for kw in keywords if kw not in matched_raw]
        matched = [normalize_skill(kw) or kw for kw in matched_raw]
        missing = sorted(
            [normalize_skill(kw) or kw for kw in missing_raw],
            key=lambda kw: demand_for(kw),
            reverse=True,
        )
        keyword_score = percentage(len(matched), len(keywords))
    else:
        source = "generic"
        matched = sorted(canonical_skills, key=demand_for, reverse=True)
        missing = []
        keyword_score = clamp(38.0 + 4.0 * len(canonical_skills), 0, 95)

    # --- structure ---------------------------------------------------------
    structure_score = (
        (15 if sections["summary"] else 0)
        + (35 if sections["experience"] else 0)
        + (20 if sections["education"] else 0)
        + (20 if sections["skills"] else 0)
        + (10 if sections["projects"] else 0)
    )
    if not sections["experience"]:
        structure_score = min(structure_score, 40)

    # --- impact ------------------------------------------------------------
    quant_hits = _QUANTIFIED.findall(text)
    quantified = len(quant_hits)
    action_starts = sum(1 for bullet in bullets if bullet.strip().lower().startswith(_ACTION_VERBS))
    quant_ratio = quantified / max(1, bullet_count)
    verb_ratio = action_starts / max(1, bullet_count)
    impact_score = (
        25 + 40 * min(1.0, quant_ratio / 0.35) + 20 * min(1.0, verb_ratio / 0.5) + 15 * min(1.0, bullet_count / 10)
    )
    if quantified == 0:
        impact_score = min(impact_score, 55)

    # --- formatting --------------------------------------------------------
    has_email = bool(_EMAIL.search(text))
    has_phone = bool(_PHONE.search(text))
    formatting_score = 100.0
    if not has_email:
        formatting_score -= 25
    if not has_phone:
        formatting_score -= 12
    if text.count("|") >= 6:
        formatting_score -= 10
    if re.search(r"(?i)references?\s+(?:available|upon request)", text):
        formatting_score -= 8
    if not _YEAR.search(text):
        formatting_score -= 12
    if word_count < 250:
        formatting_score -= 12
    elif word_count > 1300:
        formatting_score -= 8
    if len(_ALL_CAPS_LINE.findall(text)) >= 3:
        formatting_score -= 6
    unusual = sum(1 for char in text if ord(char) > 0x2E80)
    if unusual > max(20, len(text) * 0.02):
        formatting_score -= 5
    formatting_score = clamp(formatting_score, 0, 100)

    # --- readability -------------------------------------------------------
    sentences = [s for s in re.split(r"[.!?]+", text) if len(s.split()) >= 3]
    avg_sentence = word_count / max(1, len(sentences))
    readability_score = 100 - abs(avg_sentence - 16) * 3.5
    if bullet_count:
        avg_bullet = sum(len(b.split()) for b in bullets) / max(1, bullet_count)
        if avg_bullet > 32:
            readability_score -= 12
        elif avg_bullet < 6:
            readability_score -= 8
    readability_score = clamp(readability_score, 20, 100)

    subscores = ATSSubscores(
        keyword_coverage=round(keyword_score, 1),
        structure=round(structure_score, 1),
        impact=round(impact_score, 1),
        formatting=round(formatting_score, 1),
        readability=round(readability_score, 1),
    )
    overall = round(
        0.35 * subscores.keyword_coverage
        + 0.20 * subscores.structure
        + 0.20 * subscores.impact
        + 0.15 * subscores.formatting
        + 0.10 * subscores.readability,
        1,
    )

    # --- issues ------------------------------------------------------------
    if keyword_score < 60 and keywords:
        issues.append(
            Issue(
                code="keyword_gap",
                message=(f"Only {keyword_score:.0f}% of the target keywords appear in the resume."),
                severity=Severity.HIGH,
                fix=("Add the most relevant missing keywords where you can evidence them: " + ", ".join(missing[:6])),
            )
        )
    if quantified == 0:
        issues.append(
            Issue(
                code="no_quantified_impact",
                message="No quantified achievements were detected.",
                severity=Severity.HIGH,
                fix="Rewrite bullets as outcome + metric, e.g. 'cut p95 latency from 820ms to 240ms'.",
            )
        )
    elif quant_ratio < 0.2:
        issues.append(
            Issue(
                code="low_quantified_ratio",
                message="Fewer than one in five bullets contains a measurable result.",
                severity=Severity.MEDIUM,
                fix="Aim for a metric in at least 40% of experience bullets.",
            )
        )
    if not has_email:
        issues.append(
            Issue(
                code="missing_email",
                message="No email address was detected.",
                severity=Severity.CRITICAL,
                fix="Add a professional email in the header.",
            )
        )
    if not has_phone:
        issues.append(
            Issue(
                code="missing_phone",
                message="No phone number was detected.",
                severity=Severity.MEDIUM,
                fix="Add a phone number with country code.",
            )
        )
    if not sections["experience"]:
        issues.append(
            Issue(
                code="missing_experience_section",
                message="No experience section heading was detected.",
                severity=Severity.HIGH,
                fix="Add an 'Experience' heading that ATS parsers can recognise.",
            )
        )
    if not sections["skills"]:
        issues.append(
            Issue(
                code="missing_skills_section",
                message="No skills section heading was detected.",
                severity=Severity.MEDIUM,
                fix="Add a 'Technical Skills' section grouped by category.",
            )
        )
    if text.count("|") >= 6:
        issues.append(
            Issue(
                code="table_layout",
                message="The resume appears to use tables, which ATS parsers often mangle.",
                severity=Severity.MEDIUM,
                fix="Replace tables with single-column text.",
            )
        )
    if word_count < 250:
        issues.append(
            Issue(
                code="too_short",
                message=f"Only {word_count} words; the resume may look thin.",
                severity=Severity.HIGH,
                fix="Expand experience bullets with context, action and measurable result.",
            )
        )
    elif word_count > 1300:
        issues.append(
            Issue(
                code="too_long",
                message=f"{word_count} words is long for most roles.",
                severity=Severity.LOW,
                fix="Cut to the strongest 1-2 pages; remove older, less relevant detail.",
            )
        )
    if not _YEAR.search(text):
        issues.append(
            Issue(
                code="missing_dates",
                message="No dated experience was detected.",
                severity=Severity.HIGH,
                fix="Add start/end dates (e.g. 'Mar 2022 - Present') to each role.",
            )
        )
    if re.search(r"(?i)references?\s+(?:available|upon request)", text):
        issues.append(
            Issue(
                code="references_line",
                message="'References available on request' wastes a line.",
                severity=Severity.LOW,
                fix="Remove it; recruiters assume references are available.",
            )
        )
    if not _LINKEDIN.search(text) and not _GITHUB.search(text):
        issues.append(
            Issue(
                code="no_professional_links",
                message="No LinkedIn or GitHub link detected.",
                severity=Severity.LOW,
                fix="Add a LinkedIn URL, and a GitHub URL for technical roles.",
            )
        )

    verdict = "pass" if overall >= 80 else "borderline" if overall >= 65 else "needs_work"

    return ATSAnalysis(
        overall=overall,
        subscores=subscores,
        matched_keywords=unique_preserving_order(matched)[:24],
        missing_keywords=unique_preserving_order(missing)[:16],
        issues=issues,
        verdict=verdict,
        keyword_source=source,
    )


def _target_keywords(target_role: str | None, job_description: str | None) -> tuple[list[str], str]:
    if job_description and job_description.strip():
        keywords = _extract_keywords(job_description, limit=22)
        if target_role:
            keywords = unique_preserving_order([*keywords, *role_requirements(target_role).keywords])
        return keywords[:26], "job_description"
    if target_role and target_role.strip():
        return role_requirements(target_role).keywords, "role"
    return [], "generic"


def _extract_keywords(text: str, *, limit: int = 20) -> list[str]:
    found = [str(item["name"]) for item in detect_skills(text, max_skills=limit)]
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9+#./-]{2,}", text)
    counts = Counter(token.lower() for token in tokens if token.lower() not in _GENERIC_STOPWORDS)
    ranked = [token for token, _ in counts.most_common(limit * 2)]
    return unique_preserving_order([*found, *ranked])[:limit]


def _keyword_present(lowered_text: str, keyword: str) -> bool:
    escaped = re.escape(keyword.lower())
    pattern = rf"(?<![\w]){escaped}(?![\w])"
    if re.search(pattern, lowered_text):
        return True
    # Multi-word keywords often appear with different spacing/hyphenation.
    flexible = re.escape(keyword.lower()).replace(r"\ ", r"[\s\-]+")
    return bool(re.search(rf"(?<![\w]){flexible}(?![\w])", lowered_text))


def _fallback_bullet_count(text: str) -> int:
    experience = SECTION_PATTERNS["experience"].search(text)
    scope = text[experience.end() :] if experience else text
    return sum(1 for line in scope.splitlines() if len(line.split()) >= 6)


__all__ = ["ATSInput", "ATSScorerTool", "score_resume"]
