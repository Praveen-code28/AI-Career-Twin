"""ATS analysis agent.

The numeric score is always produced by the deterministic :mod:`app.tools.ats`
scorer so it stays explainable and reproducible. The language model only adds
qualitative judgement — skill/experience alignment, missing qualifications and
rewrite suggestions — and its output is optional: if the provider fails, the
agent returns the deterministic analysis on its own.
"""

from __future__ import annotations

from pydantic import Field

from app.agents.base import BaseAgent
from app.constants import AgentName
from app.exceptions import CareerTwinError
from app.logging import get_logger
from app.models.common import Evidence, Issue, Recommendation, ResponseModel, Score100
from app.models.resume import ATSAnalysis
from app.providers.base import TaskKind

logger = get_logger(__name__)


class _ATSReview(ResponseModel):
    """Optional model-authored layer over the deterministic score."""

    skill_alignment: Score100 = 0
    experience_alignment: Score100 = 0
    missing_qualifications: list[str] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    summary: str = ""


class ATSAgentReport(ResponseModel):
    """Public, structured output of the ATS agent."""

    overall: Score100 = 0
    skill_alignment: Score100 = 0
    experience_alignment: Score100 = 0
    keyword_coverage: Score100 = 0
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    missing_qualifications: list[str] = Field(default_factory=list)
    issues: list[Issue] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    verdict: str = "needs_work"
    summary: str = ""
    deterministic: ATSAnalysis
    provider: str | None = None
    model: str | None = None
    warnings: list[str] = Field(default_factory=list)


class ATSAgent(BaseAgent):
    name = AgentName.ATS.value
    title = "ATS Analysis Agent"
    description = (
        "Compares a resume against a job description, producing an explainable "
        "heuristic match score, keyword coverage, missing qualifications and "
        "grounded improvement recommendations."
    )
    skills = ("ats scoring", "job description matching", "keyword analysis", "resume feedback")
    stage = "assessment"
    tool_names = ("ats_scorer", "skill_normalizer")
    task_kind = TaskKind.ATS_DEEP
    temperature = 0.15
    system_prompt = """
You are an expert recruiter and resume coach. You compare a resume with a job
description and explain the gap honestly. Never invent experience the candidate
does not have. Score alignment on evidence found in the resume, not on
aspirations. Recommendations must be specific actions the candidate can take,
and must not fabricate metrics or employers.
""".strip()

    async def evaluate(
        self,
        *,
        text: str,
        session_id: str,
        job_description: str | None = None,
        target_role: str | None = None,
    ) -> ATSAgentReport:
        warnings: list[str] = []
        bundle = await self.gather(
            session_id=session_id,
            payload={
                "text": text,
                "job_description": job_description,
                "target_role": target_role,
            },
            names=["ats_scorer", "skill_normalizer"],
            timeout=30,
        )
        detection = bundle.get("skill_normalizer")
        detected = [skill.name for skill in detection.skills] if detection else []
        deterministic: ATSAnalysis = bundle.get("ats_scorer") or _fallback_score(
            text, job_description=job_description, target_role=target_role, detected=detected
        )

        review: _ATSReview | None = None
        provider: str | None = None
        model: str | None = None
        if job_description or target_role:
            try:
                result = await self.think(
                    _ATSReview,
                    user=self._prompt(text, deterministic, job_description, target_role),
                )
                review = result.value
                model = result.model
                provider = "hybrid"
            except CareerTwinError as exc:
                warnings.append(f"LLM review skipped: {exc.message}")
                logger.warning("ats_llm_review_skipped", extra={"reason": exc.message})

        recommendations = list(review.recommendations) if review else []
        if not recommendations:
            recommendations = [
                Recommendation(
                    action=issue.fix or issue.message,
                    rationale="Flagged by the deterministic resume checks.",
                    priority=_priority_for(issue.severity.value),
                )
                for issue in deterministic.issues[:6]
                if issue.fix
            ]

        return ATSAgentReport(
            overall=deterministic.overall,
            skill_alignment=review.skill_alignment if review else deterministic.subscores.keyword_coverage,
            experience_alignment=review.experience_alignment if review else deterministic.subscores.impact,
            keyword_coverage=deterministic.subscores.keyword_coverage,
            matched_keywords=deterministic.matched_keywords,
            missing_keywords=deterministic.missing_keywords,
            missing_qualifications=review.missing_qualifications if review else [],
            issues=deterministic.issues,
            recommendations=recommendations,
            evidence=review.evidence if review else [],
            verdict=deterministic.verdict,
            summary=review.summary if review and review.summary else _deterministic_summary(deterministic),
            deterministic=deterministic,
            provider=provider,
            model=model,
            warnings=warnings,
        )

    def _prompt(
        self,
        text: str,
        ats: ATSAnalysis,
        job_description: str | None,
        target_role: str | None,
    ) -> str:
        jd = (job_description or "").strip()[:6000] or "(no job description supplied)"
        return (
            f"Target role: {target_role or 'unspecified'}\n\n"
            f"Deterministic ATS score: {ats.overall}/100 "
            f"(keyword {ats.subscores.keyword_coverage}, structure {ats.subscores.structure}, "
            f"impact {ats.subscores.impact}).\n"
            f"Matched keywords: {', '.join(ats.matched_keywords) or 'none'}\n"
            f"Missing keywords: {', '.join(ats.missing_keywords) or 'none'}\n\n"
            f"Job description:\n{jd}\n\n"
            f"Resume:\n{text[:9000]}\n\n"
            "Assess skill alignment and experience alignment (0-100), list missing "
            "qualifications, and give 3-6 concrete recommendations grounded in the resume."
        )


def _fallback_score(
    text: str,
    *,
    job_description: str | None,
    target_role: str | None,
    detected: list[str],
) -> ATSAnalysis:
    from app.tools.ats import score_resume

    return score_resume(
        text,
        target_role=target_role,
        job_description=job_description,
        detected_skills=detected,
    )


def _priority_for(severity: str) -> str:
    return {"critical": "critical", "high": "high", "medium": "medium"}.get(severity, "low")


def _deterministic_summary(ats: ATSAnalysis) -> str:
    return (
        f"Deterministic ATS score {ats.overall}/100 ({ats.verdict}). "
        f"Keyword coverage {ats.subscores.keyword_coverage}, structure {ats.subscores.structure}, "
        f"impact {ats.subscores.impact}. {len(ats.missing_keywords)} keywords missing."
    )


__all__ = ["ATSAgent", "ATSAgentReport"]
