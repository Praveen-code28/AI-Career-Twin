"""Project Auditor Agent.

GitHub facts + deterministic quality scores + model-written narrative. Fan-out
across repositories happens in the graph; this agent handles one repository and
then the portfolio-level synthesis.
"""

from __future__ import annotations

import uuid

from pydantic import Field

from app.agents.base import BaseAgent
from app.agents.prompting import prompt_json, prompt_list
from app.constants import AgentName, MemoryKind
from app.models.common import ResponseModel
from app.models.project import (
    CodeQuality,
    PortfolioEvaluation,
    ProjectAudit,
    RepoSnapshot,
)
from app.services.text import clamp, unique_preserving_order
from app.tools.quality import score_repo


class _RepoNarrative(ResponseModel):
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    portfolio_value: float = Field(default=5.0, ge=0, le=10)
    skill_signals: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    narrative: str = ""


class _PortfolioSynthesis(ResponseModel):
    standout_project: str | None = None
    narrative: str = ""
    gaps: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class ProjectAuditorAgent(BaseAgent):
    name = AgentName.PROJECT_AUDITOR.value
    title = "Project Auditor Agent"
    description = (
        "Analyses GitHub repositories, scores code quality across six dimensions "
        "and evaluates the portfolio as hiring evidence."
    )
    skills = (
        "GitHub repository analysis",
        "code quality scoring",
        "portfolio evaluation",
        "engineering signal detection",
    )
    stage = "assessment"
    tool_names = ("github_repo", "code_quality_scorer")
    temperature = 0.2
    system_prompt = """
You are a staff engineer who reviews portfolios for hiring loops. You care about
tests, CI, documentation, and whether the project solves a real problem. You are
unimpressed by stars without substance and you do not invent facts about code you
cannot see. Every claim must be traceable to the repository signals provided.
""".strip()

    async def audit_repository(
        self,
        *,
        repository: str,
        session_id: str,
        target_role: str | None = None,
    ) -> ProjectAudit:
        github_bundle = await self.gather(
            session_id=session_id,
            payload={"repository": repository},
            names=["github_repo"],
            timeout=60,
        )
        snapshot: RepoSnapshot = github_bundle.require("github_repo")

        quality_bundle = await self.gather(
            session_id=session_id,
            payload={"snapshot": snapshot},
            names=["code_quality_scorer"],
            timeout=20,
        )
        quality: CodeQuality = quality_bundle.get("code_quality_scorer") or score_repo(snapshot)

        user_prompt = f"""
Audit this GitHub repository as portfolio evidence for a
{target_role or "senior software engineering"} role.

Repository facts:
{prompt_json(snapshot, max_chars=5200)}

Deterministic quality scores:
{prompt_json(quality, max_chars=2200)}

Rules:
- strengths/weaknesses must reference concrete signals (tests, CI, README, activity, languages).
- portfolio_value 0-10: how much this project would help in a real hiring loop.
- skill_signals: technologies and practices the code actually demonstrates.
- recommendations: at most 4, ordered by hiring impact. Be specific.
- narrative: 2-4 sentences a hiring manager would find fair and useful.
"""
        result = await self.think(_RepoNarrative, user=user_prompt)
        narrative = result.value

        return ProjectAudit(
            repo_url=snapshot.url,
            repo_name=snapshot.full_name or snapshot.name,
            snapshot=snapshot,
            quality=quality,
            strengths=narrative.strengths or [f"Documented with {snapshot.metrics.readme_words} README words."]
            if snapshot.metrics.has_readme
            else narrative.strengths,
            weaknesses=narrative.weaknesses or [issue.message for issue in quality.issues[:4]],
            portfolio_value=clamp(narrative.portfolio_value, 0, 10),
            skill_signals=narrative.skill_signals or [language.language for language in snapshot.languages[:3]],
            recommendations=narrative.recommendations or [issue.fix for issue in quality.issues if issue.fix][:4],
            narrative=narrative.narrative
            or " ".join(quality.rationale[:3])
            or "Repository analysed from public metadata.",
        )

    async def evaluate_portfolio(
        self,
        *,
        projects: list[ProjectAudit],
        session_id: str,
        target_role: str | None = None,
    ) -> PortfolioEvaluation:
        if not projects:
            from app.exceptions import AgentExecutionError

            raise AgentExecutionError("No repositories could be audited.")

        quality_scores = [project.quality.overall for project in projects]
        best = max(quality_scores)
        mean = sum(quality_scores) / len(quality_scores)
        languages = {project.snapshot.primary_language for project in projects if project.snapshot.primary_language}
        diversity = min(1.0, len(languages) / 3)
        overall = round(0.55 * mean + 0.30 * best + 0.15 * diversity * 100, 1)

        rows = [
            (
                f"- {project.repo_name} [{project.snapshot.primary_language or 'n/a'}, "
                f"{project.snapshot.metrics.stars} stars, quality {project.quality.overall:.0f}] "
                f"tests={project.snapshot.metrics.has_tests}, ci={project.snapshot.metrics.has_ci}. "
                f"Signals: {', '.join(project.skill_signals[:6]) or 'none'}."
            )
            for project in projects
        ]
        user_prompt = f"""
Evaluate this project portfolio for a {target_role or "senior engineering"} role.

Projects:
{prompt_list(rows, max_items=10)}

Portfolio score: {overall:.0f}/100 (computed from per-project quality, best project and language diversity).

Rules:
- standout_project must be exactly one of the project names above.
- gaps: what a hiring manager would still want to see (be honest, not generic).
- recommendations: 3-5 concrete portfolio moves with the highest hiring impact.
- narrative: 3-5 sentences summarising the portfolio's signal.
"""
        result = await self.think(_PortfolioSynthesis, user=user_prompt)
        synthesis = result.value

        names = {project.repo_name.lower(): project.repo_name for project in projects}
        standout = (
            names.get((synthesis.standout_project or "").lower())
            or max(projects, key=lambda project: project.quality.overall).repo_name
        )

        deterministic_gaps: list[str] = []
        if not any(project.snapshot.metrics.has_tests for project in projects):
            deterministic_gaps.append("No project has an automated test suite.")
        if not any(project.snapshot.metrics.has_ci for project in projects):
            deterministic_gaps.append("No CI pipeline demonstrates engineering discipline.")
        if len(languages) <= 1:
            deterministic_gaps.append("Portfolio shows a single language; breadth is unproven.")
        if not any(project.snapshot.metrics.has_readme for project in projects):
            deterministic_gaps.append("Projects lack documentation.")

        portfolio = PortfolioEvaluation(
            portfolio_id=f"portfolio_{uuid.uuid4().hex[:12]}",
            projects=projects,
            overall_score=overall,
            standout_project=standout,
            narrative=synthesis.narrative
            or f"Portfolio quality {overall:.0f}/100 across {len(projects)} repositories.",
            skill_signals=unique_preserving_order([signal for project in projects for signal in project.skill_signals])[
                :20
            ],
            gaps=unique_preserving_order([*synthesis.gaps, *deterministic_gaps])[:8],
            recommendations=unique_preserving_order(
                [
                    *synthesis.recommendations,
                    *(rec for project in projects for rec in project.recommendations),
                ]
            )[:8],
            model=result.model,
        )

        await self.remember(
            session_id,
            (
                f"Portfolio audited: {len(projects)} repo(s), score {overall:.0f}/100, "
                f"standout={standout}. Gaps: {'; '.join(portfolio.gaps[:4]) or 'none'}."
            ),
            kind=MemoryKind.EVALUATION,
            importance=0.7,
            metadata={"portfolio_id": portfolio.portfolio_id, "score": overall},
        )
        return portfolio


__all__ = ["ProjectAuditorAgent"]
