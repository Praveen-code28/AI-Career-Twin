"""Report Agent.

Assembles a final, honest report from whatever stages the candidate actually
completed. Missing stages are marked as missing — never fabricated.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from pydantic import Field

from app.agents.base import BaseAgent
from app.agents.career_twin import readiness_for
from app.agents.digest import resume_digest
from app.constants import AgentName, ArtifactKind, MemoryKind
from app.models.career import CareerTwin, FutureTrends
from app.models.common import ResponseModel, Score100
from app.models.company import CompanyAnalysis
from app.models.interview import InterviewSession, Scorecard
from app.models.project import PortfolioEvaluation
from app.models.report import FinalReport, ReportSection, ScoreSummary
from app.models.resume import ResumeAnalysis
from app.models.roadmap import Roadmap
from app.services.text import clamp


class _ReportSynthesis(ResponseModel):
    executive_summary: str = ""
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    top_actions: list[str] = Field(default_factory=list)


class ReportAgent(BaseAgent):
    name = AgentName.REPORT.value
    title = "Report Agent"
    description = (
        "Aggregates resume, career, portfolio, interview and roadmap artefacts "
        "into an executive readiness report with prioritised actions."
    )
    skills = (
        "evidence aggregation",
        "executive summarisation",
        "readiness scoring",
        "action prioritisation",
    )
    stage = "synthesis"
    tool_names = ()
    temperature = 0.2
    system_prompt = """
You write hiring-panel-quality reports. You are direct, evidence-based and
constructive. You never invent a stage the candidate did not complete, never
inflate a score, and you prioritise actions by expected impact rather than by
how easy they are to say.
""".strip()

    async def generate(self, *, session_id: str) -> FinalReport:
        store = self.deps.memory
        kinds = [
            ArtifactKind.RESUME_ANALYSIS,
            ArtifactKind.CAREER_TWIN,
            ArtifactKind.FUTURE_TRENDS,
            ArtifactKind.COMPANY_ANALYSIS,
            ArtifactKind.PORTFOLIO_EVALUATION,
            ArtifactKind.INTERVIEW_SESSION,
            ArtifactKind.INTERVIEW_SCORECARD,
            ArtifactKind.ROADMAP,
        ]
        loaded = await asyncio.gather(*(store.get_latest_artifact(session_id, kind) for kind in kinds))
        raw: dict[str, dict[str, Any] | None] = {
            str(kind): (payload if latest else None)
            for kind, latest in zip(kinds, loaded, strict=True)
            for payload in ([latest[1]] if latest else [None])
        }

        resume_analysis = _validate(ResumeAnalysis, raw[ArtifactKind.RESUME_ANALYSIS])
        career_twin = _validate(CareerTwin, raw[ArtifactKind.CAREER_TWIN])
        trends = _validate(FutureTrends, raw[ArtifactKind.FUTURE_TRENDS])
        company = _validate(CompanyAnalysis, raw[ArtifactKind.COMPANY_ANALYSIS])
        portfolio = _validate(PortfolioEvaluation, raw[ArtifactKind.PORTFOLIO_EVALUATION])
        interview = _validate(InterviewSession, raw[ArtifactKind.INTERVIEW_SESSION])
        scorecard = _validate(Scorecard, raw[ArtifactKind.INTERVIEW_SCORECARD])
        roadmap = _validate(Roadmap, raw[ArtifactKind.ROADMAP])

        if not any([resume_analysis, career_twin, portfolio, scorecard, roadmap, company]):
            from app.exceptions import ArtifactNotFoundError

            raise ArtifactNotFoundError(
                "This session has no analyses to report on yet.",
                details={"session_id": session_id, "hint": "Start with /upload_resume."},
            )

        scores: list[ScoreSummary] = []
        if resume_analysis:
            scores.append(ScoreSummary(name="Resume ATS", score=resume_analysis.ats.overall))
        if career_twin:
            scores.append(ScoreSummary(name="Role match", score=career_twin.match_score))
        if portfolio:
            scores.append(ScoreSummary(name="Portfolio", score=portfolio.overall_score))
        if scorecard:
            scores.append(ScoreSummary(name="Interview", score=scorecard.overall_score))

        overall = _overall_readiness(
            resume=resume_analysis.ats.overall if resume_analysis else None,
            career=career_twin.match_score if career_twin else None,
            portfolio=portfolio.overall_score if portfolio else None,
            interview=scorecard.overall_score if scorecard else None,
        )

        sections = _build_sections(
            resume_analysis, career_twin, portfolio, company, trends, scorecard, roadmap, interview
        )
        digest = _report_digest(resume_analysis, career_twin, portfolio, company, trends, scorecard, roadmap)
        result = await self.think(_ReportSynthesis, user=digest)

        synthesis = result.value
        strengths = synthesis.strengths or _fallback_strengths(resume_analysis, career_twin, portfolio)
        gaps = synthesis.gaps or _fallback_gaps(career_twin, portfolio)
        top_actions = synthesis.top_actions or _fallback_actions(career_twin, scorecard, roadmap)

        report = FinalReport(
            report_id=f"report_{uuid.uuid4().hex[:12]}",
            session_id=session_id,
            candidate_name=(resume_analysis.resume.candidate_name if resume_analysis else "Candidate"),
            target_role=(career_twin.target_role if career_twin else roadmap.target_role if roadmap else None),
            generated_at=datetime.now(UTC),
            executive_summary=synthesis.executive_summary
            or _fallback_summary(overall, career_twin, scorecard, portfolio),
            overall_readiness=overall,
            readiness_level=readiness_for(overall),
            scores=scores,
            sections=sections,
            strengths=strengths[:6],
            gaps=gaps[:6],
            top_actions=top_actions[:6],
            hire_recommendation=scorecard.recommendation if scorecard else None,
            model=result.model,
        )

        await self.remember(
            session_id,
            (
                f"Final report generated: readiness {overall:.0f}/100, "
                f"{len(sections)} sections ({sum(1 for s in sections if s.status == 'missing')} missing)."
            ),
            kind=MemoryKind.MILESTONE,
            importance=0.9,
            metadata={"report_id": report.report_id, "readiness": overall},
        )
        return report


def _validate(model: type[Any], payload: dict[str, Any] | None) -> Any:
    if payload is None:
        return None
    try:
        return model.model_validate(payload)
    except Exception:
        return None


def _overall_readiness(
    *,
    resume: float | None,
    career: float | None,
    portfolio: float | None,
    interview: float | None,
) -> Score100:
    weighted = [
        (resume, 0.20),
        (career, 0.30),
        (portfolio, 0.15),
        (interview, 0.35),
    ]
    available = [(score, weight) for score, weight in weighted if score is not None]
    if not available:
        return 0.0
    total_weight = sum(weight for _, weight in available)
    value = sum(score * weight for score, weight in available) / total_weight
    return round(clamp(value, 0, 100), 1)


def _build_sections(
    resume: ResumeAnalysis | None,
    twin: CareerTwin | None,
    portfolio: PortfolioEvaluation | None,
    company: CompanyAnalysis | None,
    trends: FutureTrends | None,
    scorecard: Scorecard | None,
    roadmap: Roadmap | None,
    interview: InterviewSession | None,
) -> list[ReportSection]:
    sections: list[ReportSection] = [
        ReportSection(
            id="resume",
            title="Resume intelligence",
            status="available" if resume else "missing",
            score=resume.ats.overall if resume else None,
            summary=resume.summary if resume else "",
            highlights=resume.strengths[:4] if resume else [],
            missing_reason=None if resume else "Run /upload_resume to generate this section.",
        ),
        ReportSection(
            id="career",
            title="Career twin",
            status="available" if twin else "missing",
            score=twin.match_score if twin else None,
            summary=twin.summary if twin else "",
            highlights=[gap.skill for gap in twin.gaps[:5]] if twin else [],
            missing_reason=None if twin else "Run /create_career_twin with a target role.",
        ),
        ReportSection(
            id="portfolio",
            title="Project audit",
            status="available" if portfolio else "missing",
            score=portfolio.overall_score if portfolio else None,
            summary=portfolio.narrative if portfolio else "",
            highlights=(
                [f"Standout: {portfolio.standout_project}"] if portfolio and portfolio.standout_project else []
            ),
            missing_reason=None if portfolio else "Run /project_audit with GitHub repositories.",
        ),
        ReportSection(
            id="interview",
            title="Interview performance",
            status="available" if scorecard else "missing",
            score=scorecard.overall_score if scorecard else None,
            summary=scorecard.summary if scorecard else "",
            highlights=([f"{d.name}: {d.score:.1f}/10" for d in scorecard.dimensions[:4]] if scorecard else []),
            missing_reason=None if scorecard else "Run an interview simulation and evaluate at least one answer.",
        ),
        ReportSection(
            id="company",
            title="Company readiness",
            status="available" if company else "missing",
            score=company.fit.overall if company else None,
            summary=company.summary if company else "",
            highlights=company.role_expectations[:4] if company else [],
            missing_reason=None if company else "Run /company_analysis for a target company.",
        ),
        ReportSection(
            id="trends",
            title="Future trends",
            status="available" if trends else "missing",
            summary=trends.summary if trends else "",
            highlights=[trend.technology for trend in trends.trends[:4]] if trends else [],
            missing_reason=None if trends else "Generate a career twin with trends enabled.",
        ),
        ReportSection(
            id="roadmap",
            title="Learning roadmap",
            status="available" if roadmap else "missing",
            summary=roadmap.rationale if roadmap else "",
            highlights=[phase.name for phase in roadmap.phases[:5]] if roadmap else [],
            missing_reason=None if roadmap else "Run /generate_roadmap to get a plan.",
        ),
    ]
    _ = interview  # session metadata is used for context but not surfaced separately
    return sections


def _report_digest(
    resume: ResumeAnalysis | None,
    twin: CareerTwin | None,
    portfolio: PortfolioEvaluation | None,
    company: CompanyAnalysis | None,
    trends: FutureTrends | None,
    scorecard: Scorecard | None,
    roadmap: Roadmap | None,
) -> str:
    lines: list[str] = ["Produce the final career readiness report."]
    if resume:
        lines += [
            "\n## Resume",
            resume_digest(resume.resume, max_chars=2200),
            f"ATS {resume.ats.overall:.0f}/100 ({resume.ats.verdict}); "
            f"missing keywords: {', '.join(resume.ats.missing_keywords[:6]) or 'none'}",
        ]
    if twin:
        lines += [
            "\n## Career twin",
            f"Match {twin.match_score:.0f}/100 ({twin.readiness.value}) for {twin.target_role}",
            f"Gaps: {', '.join(g.skill for g in twin.gaps[:6]) or 'none'}",
            f"Strengths: {', '.join(twin.strengths[:4]) or 'none'}",
        ]
    if portfolio:
        lines += [
            "\n## Portfolio",
            f"Score {portfolio.overall_score:.0f}/100 across {len(portfolio.projects)} repos; "
            f"standout={portfolio.standout_project}",
            f"Gaps: {'; '.join(portfolio.gaps[:4]) or 'none'}",
        ]
    if scorecard:
        weakest = sorted(scorecard.dimensions, key=lambda d: d.score)[:2]
        lines += [
            "\n## Interview",
            f"Score {scorecard.overall_score:.0f}/100; recommendation={scorecard.recommendation.value}",
            f"Weakest: {', '.join(f'{d.name} {d.score:.1f}/10' for d in weakest) or 'unknown'}",
            f"Weaknesses: {'; '.join(scorecard.weaknesses[:4]) or 'none'}",
        ]
    if company:
        lines += [
            "\n## Company fit",
            f"{company.company.name} — {company.role}: fit {company.fit.overall:.0f}/100",
        ]
    if trends:
        lines += [
            "\n## Trends",
            f"{', '.join(trend.technology for trend in trends.trends[:5]) or 'none'}",
        ]
    if roadmap:
        lines += [
            "\n## Roadmap",
            f"{len(roadmap.phases)} phases over {roadmap.horizon_weeks} weeks; "
            f"{roadmap.total_hours}h total. Quick wins: {'; '.join(roadmap.quick_wins[:3]) or 'none'}",
        ]

    lines.append(
        "\n## Instructions\n"
        "- executive_summary: 4-6 sentences, evidence-based, honest about gaps.\n"
        "- strengths: 3-5 specific strengths with evidence from the sections.\n"
        "- gaps: 3-5 specific gaps that most affect hiring outcomes.\n"
        "- top_actions: 4-6 ordered actions; the first must be doable this week.\n"
        "- Never mention a stage that is absent."
    )
    return "\n".join(lines)


def _fallback_strengths(
    resume: ResumeAnalysis | None,
    twin: CareerTwin | None,
    portfolio: PortfolioEvaluation | None,
) -> list[str]:
    values: list[str] = []
    if resume:
        values.extend(resume.strengths[:3])
    if twin:
        values.extend(twin.strengths[:3])
    if portfolio and portfolio.standout_project:
        values.append(f"Strongest portfolio evidence: {portfolio.standout_project}")
    return values[:5]


def _fallback_gaps(twin: CareerTwin | None, portfolio: PortfolioEvaluation | None) -> list[str]:
    values: list[str] = []
    if twin:
        values.extend(f"Skill gap: {gap.skill}" for gap in twin.gaps[:4])
    if portfolio:
        values.extend(portfolio.gaps[:3])
    return values[:6]


def _fallback_actions(twin: CareerTwin | None, scorecard: Scorecard | None, roadmap: Roadmap | None) -> list[str]:
    actions: list[str] = []
    if roadmap:
        actions.extend(roadmap.quick_wins[:3])
    if twin:
        actions.extend(f"Build a small project that demonstrates {item.skill}." for item in twin.recommendations[:2])
    if scorecard:
        actions.extend(scorecard.next_steps[:2])
    return actions[:6]


def _fallback_summary(
    overall: float,
    twin: CareerTwin | None,
    scorecard: Scorecard | None,
    portfolio: PortfolioEvaluation | None,
) -> str:
    parts = [f"Overall readiness is {overall:.0f}/100."]
    if twin:
        parts.append(
            f"Role match for {twin.target_role} is {twin.match_score:.0f}/100 with {len(twin.gaps)} identified gaps."
        )
    if scorecard:
        parts.append(
            f"Interview performance is {scorecard.overall_score:.0f}/100 "
            f"({scorecard.recommendation.value.replace('_', ' ')})."
        )
    if portfolio:
        parts.append(f"Portfolio evidence scores {portfolio.overall_score:.0f}/100.")
    return " ".join(parts)


__all__ = ["ReportAgent"]
