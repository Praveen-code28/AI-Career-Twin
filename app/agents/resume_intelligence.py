"""Resume Intelligence Agent.

Responsibilities: resume parsing (via tool), skill extraction, ATS scoring and
project extraction. The LLM extracts structure; deterministic tools provide the
score so results are reproducible and explainable.
"""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime

from pydantic import Field

from app.agents.base import BaseAgent
from app.agents.prompting import prompt_list
from app.constants import AgentName, MemoryKind
from app.models.common import Evidence, Priority, Recommendation, ResponseModel, Severity
from app.models.resume import (
    ATSAnalysis,
    CategoryGroup,
    Certification,
    ContactInfo,
    EducationEntry,
    ExperienceEntry,
    ProjectEntry,
    ResumeAnalysis,
    ResumeProfile,
    Skill,
    SkillCategory,
    SkillInventory,
)
from app.models.tools import SkillDetection
from app.tools.ats import score_resume
from app.tools.roles import recommend_roles
from app.tools.taxonomy import (
    LEVEL_WEIGHT,
    demand_for,
    level_from_years,
    normalize_skill,
)

_RESUME_CHARS = 16_000


class _ResumeExtraction(ResponseModel):
    """Schema handed to the model (a subset of the public ResumeProfile)."""

    candidate_name: str = "Candidate"
    headline: str | None = None
    summary: str = ""
    contact: ContactInfo = Field(default_factory=ContactInfo)
    total_years_experience: float = Field(default=0, ge=0, le=50)
    seniority: str = "mid"
    skills: list[Skill] = Field(default_factory=list)
    experiences: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    leadership_signals: list[str] = Field(default_factory=list)
    domain_expertise: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    improvement_recommendations: list[Recommendation] = Field(default_factory=list)


class ResumeIntelligenceAgent(BaseAgent):
    name = AgentName.RESUME_INTELLIGENCE.value
    title = "Resume Intelligence Agent"
    description = (
        "Parses resumes into structured profiles, extracts skills with evidence, "
        "extracts projects and computes an explainable ATS score."
    )
    skills = (
        "resume parsing",
        "skill extraction",
        "ATS scoring",
        "project extraction",
        "candidate profiling",
    )
    stage = "assessment"
    tool_names = ("skill_normalizer", "ats_scorer")
    temperature = 0.15
    system_prompt = """
You are a senior technical recruiter who has reviewed 20,000+ engineering resumes.
You extract facts with forensic accuracy and never invent experience, employers,
dates, degrees or metrics. You are precise about seniority: a candidate who has
only built side projects is not senior, and 2 years of Python is not expert.
Every skill you emit must be supported by the resume text.
""".strip()

    async def analyze(
        self,
        *,
        text: str,
        session_id: str,
        filename: str | None = None,
        source_type: str = "text",
        target_role: str | None = None,
        resume_id: str | None = None,
    ) -> ResumeAnalysis:
        # 1. Deterministic skill detection.
        detection_bundle = await self.gather(
            session_id=session_id,
            payload={"text": text},
            names=["skill_normalizer"],
        )
        detection = detection_bundle.get("skill_normalizer")
        detected_names = [skill.name for skill in detection.skills] if detection else []

        # 2. Deterministic ATS score, enriched by detected skills.
        ats_bundle = await self.gather(
            session_id=session_id,
            payload={
                "text": text,
                "target_role": target_role,
                "detected_skills": detected_names,
            },
            names=["ats_scorer"],
            timeout=30,
        )
        ats: ATSAnalysis = ats_bundle.get("ats_scorer") or score_resume(
            text, target_role=target_role, detected_skills=detected_names
        )

        # 3. Structured extraction by the model.
        user_prompt = self._build_prompt(
            text=text,
            target_role=target_role,
            detected=detection,
            ats=ats,
        )
        result = await self.think(_ResumeExtraction, user=user_prompt)
        extraction = result.value

        resume_id = resume_id or f"res_{uuid.uuid4().hex[:12]}"
        skills = _merge_skills(extraction.skills, detection)
        years = max(
            round(float(extraction.total_years_experience or 0), 1),
            _estimate_years(extraction.experiences),
        )
        recommended = recommend_roles([skill.name for skill in skills])[:4]

        profile = ResumeProfile(
            resume_id=resume_id,
            candidate_name=extraction.candidate_name.strip() or "Candidate",
            headline=extraction.headline,
            summary=extraction.summary or _fallback_summary(extraction, years),
            contact=extraction.contact,
            total_years_experience=min(50.0, years),
            seniority=_normalise_seniority(extraction.seniority, years),
            skills=skills,
            experiences=extraction.experiences,
            education=extraction.education,
            projects=extraction.projects,
            certifications=extraction.certifications,
            languages=extraction.languages,
            word_count=len(text.split()),
            source_filename=filename,
            source_type=source_type,
            parsed_at=datetime.now(UTC),
        )

        inventory = _build_inventory(profile, extraction)
        risks = _merge_risks(extraction.improvement_recommendations, ats)
        evidence = [
            Evidence(
                claim=f"{skill.name} — {skill.level.value}" + (f", {skill.years:.0f}y" if skill.years else ""),
                source="resume.skills",
                confidence=min(0.95, max(0.4, skill.confidence)),
            )
            for skill in skills[:8]
        ]

        analysis = ResumeAnalysis(
            resume=profile,
            ats=ats,
            inventory=inventory,
            strengths=extraction.strengths or inventory.top_strengths,
            risks=risks,
            recommended_roles=recommended,
            evidence=evidence,
            summary=extraction.summary or profile.summary,
            model=result.model,
        )

        await self.remember(
            session_id,
            (
                f"Resume analysed for {profile.candidate_name}: {profile.total_years_experience}y "
                f"experience, {len(skills)} skills, ATS {ats.overall:.0f}/100. "
                f"Top skills: {', '.join(skill.name for skill in skills[:6])}."
            ),
            kind=MemoryKind.PROFILE,
            importance=0.85,
            metadata={"resume_id": resume_id, "ats": ats.overall},
        )
        return analysis

    # -- prompt -------------------------------------------------------------
    def _build_prompt(
        self,
        *,
        text: str,
        target_role: str | None,
        detected: SkillDetection | None,
        ats: ATSAnalysis,
    ) -> str:
        detected_names = [skill.name for skill in detected.skills] if detected else []
        issues = prompt_list([f"{issue.severity.value}: {issue.message}" for issue in ats.issues[:8]])
        return f"""
Extract a structured candidate profile from the resume below.

Rules:
- Use only facts present in the resume. If a field is unknown, use null or an empty list.
- Estimate total_years_experience from employment dates, merging overlapping roles.
- seniority must be one of: junior, mid, senior, staff, principal.
- skills: 8-35 canonical industry names, no duplicates. Assign level from evidence
  (beginner < intermediate < advanced < expert) and quote the supporting evidence.
- experiences: include every role, newest first. highlights must preserve metrics.
- projects: only real projects with enough detail to audit; include repo URLs when present.
- improvement_recommendations: at most 4, specific and actionable for this candidate.

Target role: {target_role or "not specified"}
Taxonomy-detected skills: {prompt_list(detected_names, max_items=40)}
ATS findings:
{issues}

RESUME:
{text}
"""


def _merge_skills(llm_skills: list[Skill], detection: SkillDetection | None) -> list[Skill]:
    merged: dict[str, Skill] = {}

    def add(skill: Skill) -> None:
        canonical = normalize_skill(skill.name) or skill.name.strip()
        if not canonical:
            return
        candidate = skill.model_copy(update={"name": canonical})
        existing = merged.get(canonical)
        if existing is None:
            merged[canonical] = candidate
            return
        keep = candidate if LEVEL_WEIGHT[candidate.level] > LEVEL_WEIGHT[existing.level] else existing
        merged[canonical] = keep.model_copy(
            update={
                "confidence": max(existing.confidence, candidate.confidence),
                "evidence": existing.evidence or candidate.evidence,
                "years": existing.years or candidate.years,
            }
        )

    for skill in llm_skills:
        add(skill)

    if detection is not None:
        for item in detection.skills:
            canonical = item.name
            if canonical in merged:
                continue
            merged[canonical] = Skill(
                name=canonical,
                category=item.category,
                level=level_from_years(None, mentions=item.mentions),
                years=None,
                evidence=item.evidence,
                confidence=0.55,
            )

    ranked = sorted(
        merged.values(),
        key=lambda skill: (LEVEL_WEIGHT[skill.level] * demand_for(skill.name), skill.confidence),
        reverse=True,
    )
    return ranked[:45]


def _estimate_years(experiences: list[ExperienceEntry]) -> float:
    intervals: list[tuple[int, int]] = []
    current_year = datetime.now(UTC).year
    for experience in experiences:
        start = _year(experience.start_date)
        end = _year(experience.end_date) or current_year
        if start and end and end >= start:
            intervals.append((start, end))
    if not intervals:
        return 0.0

    total = 0.0
    intervals.sort()
    current_start, current_end = intervals[0]
    for start, end in intervals[1:]:
        if start <= current_end:
            current_end = max(current_end, end)
        else:
            total += current_end - current_start
            current_start, current_end = start, end
    total += current_end - current_start
    return round(min(total, 45.0), 1)


def _year(value: str | None) -> int | None:
    if not value:
        return None
    if re.search(r"(?i)present|current|now", value):
        return datetime.now(UTC).year
    match = re.search(r"(?:19|20)\d{2}", value)
    return int(match.group()) if match else None


def _normalise_seniority(value: str, years: float) -> str:
    lowered = (value or "").strip().lower()
    allowed = {"junior", "mid", "senior", "staff", "principal"}
    if lowered in allowed:
        return lowered
    if years >= 10:
        return "staff"
    if years >= 5:
        return "senior"
    if years >= 2:
        return "mid"
    return "junior"


def _fallback_summary(extraction: _ResumeExtraction, years: float) -> str:
    role = extraction.headline or "technology professional"
    return f"{role} with {years:.0f}+ years of experience across {len(extraction.experiences)} roles."


def _build_inventory(profile: ResumeProfile, extraction: _ResumeExtraction) -> SkillInventory:
    ranked = sorted(
        profile.skills,
        key=lambda skill: LEVEL_WEIGHT[skill.level] * demand_for(skill.name),
        reverse=True,
    )
    core = ranked[:8]
    secondary = ranked[8:18]

    grouped: dict[SkillCategory, list[str]] = {}
    for skill in profile.skills:
        grouped.setdefault(skill.category, []).append(skill.name)

    leadership = list(extraction.leadership_signals)
    if not leadership:
        leadership = [
            f"{experience.title} at {experience.company}"
            for experience in profile.experiences
            if experience.is_leadership
        ][:3]

    domains = list(extraction.domain_expertise) or [
        skill.name for skill in profile.skills if skill.category is SkillCategory.DOMAIN
    ]

    return SkillInventory(
        core_skills=core,
        secondary_skills=secondary,
        categories=[
            CategoryGroup(category=category, skills=sorted(names))
            for category, names in sorted(grouped.items(), key=lambda item: item[0].value)
        ],
        top_strengths=[skill.name for skill in core[:6]] or [str(item) for item in extraction.strengths[:6]],
        leadership_signals=leadership,
        domain_expertise=domains[:6],
    )


def _merge_risks(llm_recommendations: list[Recommendation], ats: ATSAnalysis) -> list[Recommendation]:
    recommendations = list(llm_recommendations)
    covered = " ".join(item.action.lower() for item in recommendations)

    for issue in ats.issues:
        if len(recommendations) >= 5:
            break
        if issue.severity not in {Severity.HIGH, Severity.CRITICAL}:
            continue
        if any(word in covered for word in issue.code.split("_")):
            continue
        recommendations.append(
            Recommendation(
                action=issue.fix or issue.message,
                rationale=issue.message,
                priority=(Priority.CRITICAL if issue.severity is Severity.CRITICAL else Priority.HIGH),
                impact=9.0 if issue.severity is Severity.CRITICAL else 7.0,
            )
        )
    return recommendations[:5]


__all__ = ["ResumeIntelligenceAgent"]
