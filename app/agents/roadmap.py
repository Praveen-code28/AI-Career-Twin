"""Roadmap Generation Agent.

Turns gaps and trends into a sequenced plan with a hard time budget. The LLM
proposes; deterministic validation enforces feasibility and priority coverage.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from pydantic import Field

from app.agents.base import BaseAgent
from app.agents.prompting import prompt_list
from app.constants import AgentName, MemoryKind
from app.models.career import FutureTrends, SkillGap
from app.models.common import Priority, ResponseModel
from app.models.roadmap import Milestone, Roadmap, RoadmapPhase
from app.services.text import unique_preserving_order
from app.tools.taxonomy import demand_for

_PRIORITY_RANK = {
    Priority.LOW: 1,
    Priority.MEDIUM: 2,
    Priority.HIGH: 3,
    Priority.CRITICAL: 4,
}


class _RoadmapDraft(ResponseModel):
    phases: list[RoadmapPhase] = Field(default_factory=list)
    milestones: list[Milestone] = Field(default_factory=list)
    quick_wins: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    rationale: str = ""


class RoadmapAgent(BaseAgent):
    name = AgentName.ROADMAP.value
    title = "Roadmap Generation Agent"
    description = (
        "Sequences skills, projects and milestones into a feasible weekly plan "
        "with validation against the candidate's time budget."
    )
    skills = (
        "curriculum sequencing",
        "effort estimation",
        "project-based learning design",
        "milestone planning",
    )
    stage = "planning"
    tool_names = ()
    temperature = 0.3
    system_prompt = """
You are a learning architect for experienced engineers. You design plans that
fit real calendars, favour building over consuming courses, and sequence work so
each phase produces a portfolio artefact. You do not pad plans with generic
advice, and you never exceed the stated hour budget.
""".strip()

    async def draft(
        self,
        *,
        target_role: str,
        gaps: list[SkillGap],
        session_id: str,
        horizon_weeks: int,
        hours_per_week: int,
        trends: FutureTrends | None = None,
        weaknesses: list[str] | None = None,
        focus_areas: list[str] | None = None,
        feedback: list[str] | None = None,
    ) -> Roadmap:
        ranked = _rank_gaps(gaps)
        budget = horizon_weeks * hours_per_week
        gap_rows = [
            f"- {gap.skill}: gap {gap.gap:g}/3, {gap.priority.value} priority, "
            f"demand {gap.market_demand:g}/10, target {gap.required_level.value}"
            for gap in ranked[:12]
        ]
        trend_rows = [f"- {trend.technology}: {trend.impact_on_role}" for trend in trends.trends[:5]] if trends else []
        feedback_block = (
            "\nThe previous draft was rejected. Fix these issues:\n" + prompt_list(feedback) if feedback else ""
        )

        user_prompt = f"""
Build a {horizon_weeks}-week learning roadmap for someone targeting
{target_role}. Time budget: {hours_per_week} hours/week (~{budget} hours total).

Priority gaps:
{prompt_list(gap_rows, max_items=12)}

Market signals:
{prompt_list(trend_rows, max_items=6)}

Interview weaknesses:
{prompt_list(weaknesses or [], max_items=8)}

Focus areas requested: {", ".join(focus_areas or []) or "none"}
{feedback_block}

Rules:
- 3-5 phases, chronological, each with a single focus and 1-3 skills from the gaps.
- duration_weeks must sum to <= {horizon_weeks}; estimated_hours must sum to <= {budget}.
- Every phase must produce something demonstrable (project, write-up, benchmark).
- milestones: one per phase at the end week, phrased as an observable outcome.
- quick_wins: 2-4 tasks completable in the first week.
- Do not recommend paid bootcamps. Prefer official docs, papers and building.
"""
        result = await self.think(_RoadmapDraft, user=user_prompt)
        draft = result.value

        phases = draft.phases or _fallback_phases(ranked, horizon_weeks, budget)
        roadmap = Roadmap(
            roadmap_id=f"roadmap_{uuid.uuid4().hex[:12]}",
            target_role=target_role,
            horizon_weeks=horizon_weeks,
            hours_per_week=hours_per_week,
            phases=phases,
            milestones=draft.milestones,
            quick_wins=draft.quick_wins,
            total_hours=sum(phase.estimated_hours for phase in phases),
            assumptions=draft.assumptions,
            rationale=draft.rationale,
            generated_at=datetime.now(UTC),
            model=result.model,
        )
        await self.remember(
            session_id,
            (
                f"Roadmap drafted for {target_role}: {len(phases)} phases over "
                f"{horizon_weeks} weeks at {hours_per_week}h/week."
            ),
            kind=MemoryKind.DECISION,
            importance=0.65,
            metadata={"roadmap_id": roadmap.roadmap_id},
        )
        return roadmap

    def finalise(self, roadmap: Roadmap) -> Roadmap:
        """Enforce the time budget, ordering and minimum completeness."""
        phases = sorted(roadmap.phases, key=lambda phase: phase.order)
        if not phases:
            return roadmap

        budget_weeks = roadmap.horizon_weeks
        budget_hours = roadmap.horizon_weeks * roadmap.hours_per_week
        total_weeks = sum(max(1, phase.duration_weeks) for phase in phases)

        scale_weeks = min(1.0, budget_weeks / total_weeks) if total_weeks else 1.0
        adjusted: list[RoadmapPhase] = []
        for index, phase in enumerate(phases, start=1):
            duration = max(1, round(phase.duration_weeks * scale_weeks))
            adjusted.append(phase.model_copy(update={"order": index, "duration_weeks": duration}))

        total_hours = sum(phase.estimated_hours for phase in adjusted)
        if total_hours > budget_hours and total_hours > 0:
            scale_hours = budget_hours / total_hours
            adjusted = [
                phase.model_copy(update={"estimated_hours": int(phase.estimated_hours * scale_hours)})
                for phase in adjusted
            ]

        milestones = sorted(
            [
                milestone.model_copy(update={"week": max(1, min(budget_weeks, milestone.week))})
                for milestone in roadmap.milestones
            ],
            key=lambda milestone: milestone.week,
        )
        if not milestones:
            cursor = 0
            for phase in adjusted:
                cursor = min(budget_weeks, cursor + phase.duration_weeks)
                milestones.append(
                    Milestone(
                        week=cursor,
                        title=f"Complete {phase.name}",
                        outcome=(
                            phase.success_metrics[0]
                            if phase.success_metrics
                            else f"{phase.focus or phase.name} demonstrated."
                        ),
                    )
                )

        quick_wins = roadmap.quick_wins or [
            "Audit your resume against the target role's top three keywords.",
            "Create a public repo for the first roadmap project.",
        ]

        return roadmap.model_copy(
            update={
                "phases": adjusted,
                "milestones": milestones,
                "quick_wins": unique_preserving_order(quick_wins)[:5],
                "total_hours": sum(phase.estimated_hours for phase in adjusted),
                "assumptions": roadmap.assumptions or [f"Assumes ~{roadmap.hours_per_week}h/week of focused work."],
            }
        )


def validate_roadmap(
    roadmap: Roadmap, *, horizon_weeks: int, hours_per_week: int, priority_skills: list[str]
) -> list[str]:
    """Return a list of concrete problems; empty means the draft is acceptable."""
    problems: list[str] = []
    if not roadmap.phases:
        return ["The roadmap has no phases."]

    if sum(max(1, phase.duration_weeks) for phase in roadmap.phases) > horizon_weeks:
        problems.append(f"Phase durations exceed the {horizon_weeks}-week horizon.")
    budget = horizon_weeks * hours_per_week
    if roadmap.total_hours > budget * 1.15:
        problems.append(f"Estimated hours ({roadmap.total_hours}) exceed the budget ({budget}).")

    covered = {skill.strip().lower() for phase in roadmap.phases for skill in phase.skills}
    required = [skill.strip().lower() for skill in priority_skills[:5]]
    missing = [skill for skill in required if skill not in covered]
    if required and len(missing) > len(required) // 2:
        problems.append("The plan does not address the highest-priority gaps: " + ", ".join(missing[:4]))

    if any(not phase.objectives for phase in roadmap.phases):
        problems.append("Every phase needs measurable objectives.")
    if not roadmap.quick_wins:
        problems.append("Add at least two quick wins for week one.")
    return problems


def _rank_gaps(gaps: list[SkillGap]) -> list[SkillGap]:
    return sorted(
        gaps,
        key=lambda gap: (
            _PRIORITY_RANK[gap.priority],
            gap.gap * demand_for(gap.skill),
            gap.market_demand,
        ),
        reverse=True,
    )


def _fallback_phases(ranked: list[SkillGap], horizon_weeks: int, budget_hours: int) -> list[RoadmapPhase]:
    top = ranked[:6]
    if not top:
        return []
    per_phase = max(1, horizon_weeks // 3)
    phases: list[RoadmapPhase] = []
    for index in range(3):
        chunk = top[index * 2 : index * 2 + 2]
        if not chunk:
            break
        phases.append(
            RoadmapPhase(
                order=index + 1,
                name=(["Close critical gaps", "Build applied depth", "Prove it publicly"][index]),
                focus=", ".join(gap.skill for gap in chunk),
                duration_weeks=per_phase,
                objectives=[f"Reach {gap.required_level.value} in {gap.skill}" for gap in chunk],
                skills=[gap.skill for gap in chunk],
                projects=[f"Ship one small project using {chunk[0].skill} with tests and a README."],
                resources=[],
                success_metrics=[f"Can explain {chunk[0].skill} trade-offs in a 20-minute interview."],
                estimated_hours=max(1, budget_hours // 3),
            )
        )
    return phases


__all__ = ["RoadmapAgent", "validate_roadmap"]
