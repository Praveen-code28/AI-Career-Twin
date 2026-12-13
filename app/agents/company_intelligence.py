"""Company Intelligence Agent.

Deterministic prior + grounded role requirements, then model-written interview
patterns, preparation plan and fit assessment. Company facts are never invented:
unknown companies are explicitly marked as inferred.
"""

from __future__ import annotations

from pydantic import Field

from app.agents.base import BaseAgent
from app.agents.digest import resume_digest
from app.agents.prompting import prompt_list
from app.constants import AgentName, MemoryKind
from app.models.common import ResponseModel
from app.models.company import (
    CompanyAnalysis,
    CompanyFit,
    CompanyProfile,
    InterviewPattern,
)
from app.models.resume import ResumeProfile
from app.models.tools import CompanyResearch, RoleRequirements
from app.services.text import clamp, truncate, unique_preserving_order
from app.tools.roles import role_requirements
from app.tools.taxonomy import normalize_skill


class _CompanySynthesis(ResponseModel):
    fit: CompanyFit = Field(default_factory=CompanyFit)
    role_expectations: list[str] = Field(default_factory=list)
    preparation_plan: list[str] = Field(default_factory=list)
    questions_to_ask: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    summary: str = ""


class CompanyIntelligenceAgent(BaseAgent):
    name = AgentName.COMPANY_INTELLIGENCE.value
    title = "Company Intelligence Agent"
    description = (
        "Analyses company profile and culture, generates likely interview patterns "
        "and builds a role-specific preparation plan."
    )
    skills = (
        "company profile analysis",
        "interview pattern generation",
        "role-specific preparation",
        "culture fit assessment",
    )
    stage = "research"
    tool_names = ("company_research", "role_requirements")
    temperature = 0.3
    system_prompt = """
You are an interview strategist who has coached engineers into large tech firms,
startups and consultancies. You distinguish verified facts from inference and say
so. You never invent company-specific trivia. Preparation advice must be concrete
enough to act on this week, and questions to ask must be genuinely useful to the
candidate rather than recruiter-pleasing filler.
""".strip()

    async def analyze(
        self,
        *,
        company: str,
        role: str,
        session_id: str,
        resume: ResumeProfile | None = None,
        industry: str | None = None,
        job_description: str | None = None,
    ) -> CompanyAnalysis:
        bundle = await self.gather(
            session_id=session_id,
            payload={
                "company": company,
                "target_role": role,
                "industry": industry,
                "resume_summary": resume_digest(resume) if resume else "",
            },
            names=["company_research", "role_requirements"],
        )
        research: CompanyResearch = bundle.get("company_research")
        requirements: RoleRequirements = bundle.get("role_requirements") or role_requirements(role)
        if research is None:
            from app.tools.company_catalog import lookup_company

            research = lookup_company(company, role=role, industry=industry)

        user_prompt = self._build_prompt(
            company=company,
            role=role,
            research=research,
            requirements=requirements,
            resume=resume,
            job_description=job_description,
        )
        result = await self.think(_CompanySynthesis, user=user_prompt)
        synthesis = result.value

        profile = _build_profile(company, research)
        patterns = _build_patterns(research)
        technical = _technical_fit(resume, research)
        fit = CompanyFit(
            overall=0.0,
            culture=clamp(synthesis.fit.culture, 0, 10),
            technical=(
                round(0.6 * technical + 0.4 * clamp(synthesis.fit.technical, 0, 10), 1)
                if technical is not None
                else clamp(synthesis.fit.technical, 0, 10)
            ),
            domain=clamp(synthesis.fit.domain, 0, 10),
            rationale=synthesis.fit.rationale,
        )
        fit = fit.model_copy(
            update={"overall": round((0.35 * fit.culture + 0.40 * fit.technical + 0.25 * fit.domain) * 10, 1)}
        )

        expectations = synthesis.role_expectations or [
            f"Demonstrated depth in {requirement.skill}" for requirement in requirements.required[:6]
        ]
        plan = synthesis.preparation_plan or [
            f"Prepare two STAR stories that evidence {requirement.skill}." for requirement in requirements.required[:4]
        ]

        analysis = CompanyAnalysis(
            company=profile,
            role=requirements.canonical_role,
            fit=fit,
            interview_patterns=patterns,
            role_expectations=unique_preserving_order(expectations)[:10],
            preparation_plan=unique_preserving_order(plan)[:10],
            questions_to_ask=unique_preserving_order(synthesis.questions_to_ask)[:8],
            red_flags=unique_preserving_order(synthesis.red_flags)[:6],
            sources=research.notes,
            summary=synthesis.summary
            or (
                f"{research.name} typically runs a {research.interview_style} process. "
                f"Fit is strongest where role requirements overlap with the candidate's evidence."
            ),
            model=result.model,
        )

        await self.remember(
            session_id,
            (
                f"Company analysis for {company} / {role}: fit {fit.overall:.0f}/100, "
                f"{len(patterns)} likely rounds, grounded={profile.is_grounded}."
            ),
            kind=MemoryKind.OBSERVATION,
            importance=0.7,
            metadata={"company": company, "role": role, "grounded": profile.is_grounded},
        )
        return analysis

    # -- prompt -------------------------------------------------------------
    def _build_prompt(
        self,
        *,
        company: str,
        role: str,
        research: CompanyResearch,
        requirements: RoleRequirements,
        resume: ResumeProfile | None,
        job_description: str | None,
    ) -> str:
        patterns = prompt_list(
            [
                f"{pattern.round_name}: {pattern.focus} ({pattern.likely_format}, ~{pattern.duration_minutes} min)"
                for pattern in research.patterns
            ]
        )
        requirements_text = prompt_list(
            [
                f"{requirement.skill}: {requirement.required_level.value}"
                + (f" (or {', '.join(requirement.alternatives)})" if requirement.alternatives else "")
                for requirement in requirements.required[:14]
            ]
        )
        jd = truncate(job_description or "", 3000) if job_description else "Not provided."

        return f"""
Produce company intelligence and a preparation plan for a candidate targeting
{role} at {company}.

Verified profile:
- Industry: {research.industry or "unknown"}
- Size band: {research.size_band}
- Interview style: {research.interview_style}
- Culture signals: {", ".join(research.culture_values) or "unknown"}
- Tech stack: {", ".join(research.tech_stack) or "unknown"}
- Grounded in public sources: {research.is_grounded}

Likely interview loop:
{patterns}

Role requirements:
{requirements_text}

Candidate evidence:
{resume_digest(resume) if resume else "No resume supplied; assess role fit only."}

Job description:
{jd}

Rules:
- Never invent specific interviewers, questions or compensation.
- preparation_plan must reference the likely rounds above and the candidate's gaps.
- questions_to_ask should reveal real engineering/product judgement.
- red_flags: risks the candidate should manage (e.g. weak grounded knowledge of the company).
- fit scores: culture, technical, domain out of 10. Explain the rationale.
"""


def _build_profile(company: str, research: CompanyResearch) -> CompanyProfile:
    return CompanyProfile(
        name=company.strip() or research.name,
        industry=research.industry,
        size_band=research.size_band,
        product_focus=research.product_focus,
        culture_values=research.culture_values,
        tech_stack=research.tech_stack,
        engineering_style=("product-led" if research.size_band == "scaleup" else research.interview_style),
        interview_style=research.interview_style,
        notes=research.signals,
        is_grounded=research.is_grounded,
    )


def _build_patterns(research: CompanyResearch) -> list[InterviewPattern]:
    patterns = [
        InterviewPattern(
            round_name=hint.round_name,
            order=index,
            focus=hint.focus,
            likely_format=hint.likely_format,
            duration_minutes=hint.duration_minutes,
            topics=[],
            evaluation_criteria=[],
            preparation=[],
        )
        for index, hint in enumerate(research.patterns, start=1)
    ]
    return patterns[:8]


def _technical_fit(resume: ResumeProfile | None, research: CompanyResearch) -> float | None:
    if resume is None or not research.tech_stack:
        return None
    candidate = {normalize_skill(skill.name) or skill.name for skill in resume.skills}
    stack = {normalize_skill(skill) or skill for skill in research.tech_stack}
    if not stack:
        return None
    overlap = len(candidate & stack) / len(stack)
    return clamp(2.0 + overlap * 8.0, 0, 10)


__all__ = ["CompanyIntelligenceAgent"]
