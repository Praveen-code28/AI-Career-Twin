"""Future Trends Agent.

Grounds forward-looking reasoning in curated signals. The model synthesises;
it is explicitly prevented from inventing quantitative forecasts.
"""

from __future__ import annotations

from pydantic import Field

from app.agents.base import BaseAgent
from app.agents.prompting import prompt_json
from app.constants import AgentName, MemoryKind
from app.models.career import FutureTrends, TrendInsight
from app.models.common import ResponseModel
from app.models.tools import TrendSignalSet
from app.tools.trend_catalog import select_trends


class _TrendSynthesis(ResponseModel):
    trends: list[TrendInsight] = Field(default_factory=list)
    emerging_skills: list[str] = Field(default_factory=list)
    declining_skills: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    summary: str = ""
    confidence: float = Field(default=0.6, ge=0, le=1)


class FutureTrendsAgent(BaseAgent):
    name = AgentName.FUTURE_TRENDS.value
    title = "Future Trends Agent"
    description = (
        "Analyses emerging technology, forecasts future skill demand and reasons "
        "about how industry shifts change a specific role."
    )
    skills = (
        "emerging technology analysis",
        "future skill forecasting",
        "industry trend reasoning",
        "risk and opportunity mapping",
    )
    stage = "planning"
    tool_names = ("trend_signals",)
    temperature = 0.35
    system_prompt = """
You are a technology forecaster who is allergic to hype. You separate durable
shifts from fashion, always state a horizon, and never fabricate statistics,
market sizes or adoption percentages. When evidence is weak, lower your
confidence. Every trend must explain its concrete effect on the target role.
""".strip()

    async def analyze(
        self,
        *,
        role: str,
        session_id: str,
        industry: str | None = None,
    ) -> FutureTrends:
        bundle = await self.gather(
            session_id=session_id,
            payload={"target_role": role, "industry": industry},
            names=["trend_signals"],
        )
        signals: TrendSignalSet = bundle.get("trend_signals") or select_trends(role, industry=industry)

        user_prompt = f"""
Analyse how the technology landscape will change the {role} role
({industry or "technology industry"}) over the next 24 months.

Curated signals (ground truth for direction; do not copy the wording):
{prompt_json(signals, max_chars=7000)}

Rules:
- Produce 5-8 trends, each tied to a specific change in day-to-day work for this role.
- horizon must be a range such as "6-18 months"; adoption_stage one of
  emerging, early, growing, mainstream.
- impact_score 0-10 measures magnitude for this role, not general importance.
- evidence: 1-2 short factual signals from the curated list. No statistics you cannot ground.
- emerging_skills must be skills a candidate can actually learn; declining_skills
  are practices losing value, not people.
- confidence reflects how uncertain the overall picture is (0-1).
"""
        result = await self.think(_TrendSynthesis, user=user_prompt)
        synthesis = result.value
        trends = _normalise_trends(synthesis.trends, signals)

        future = FutureTrends(
            domain=role,
            trends=trends,
            emerging_skills=synthesis.emerging_skills,
            declining_skills=synthesis.declining_skills,
            risks=synthesis.risks,
            opportunities=synthesis.opportunities,
            summary=synthesis.summary,
            confidence=min(0.85, max(0.2, synthesis.confidence)),
            model=result.model,
        )

        await self.remember(
            session_id,
            (f"Future trends for {role}: {'; '.join(trend.technology for trend in trends[:4])}."),
            kind=MemoryKind.OBSERVATION,
            importance=0.6,
            metadata={"role": role, "trends": len(trends)},
        )
        return future


def _normalise_trends(trends: list[TrendInsight], signals: TrendSignalSet) -> list[TrendInsight]:
    evidence_lookup = {signal.name.lower(): signal.evidence[:2] for signal in signals.signals}
    normalized: list[TrendInsight] = []
    seen: set[str] = set()

    for trend in trends:
        key = trend.technology.strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        evidence = trend.evidence or evidence_lookup.get(key, [])
        normalized.append(
            trend.model_copy(
                update={
                    "evidence": evidence[:2],
                    "impact_score": max(0.0, min(10.0, trend.impact_score)),
                    "confidence": max(0.2, min(0.85, trend.confidence)),
                }
            )
        )
        if len(normalized) >= 8:
            break

    if normalized:
        return normalized

    # Deterministic fallback: curated signals become trend insights.
    return [
        TrendInsight(
            technology=signal.name,
            category=signal.category,
            horizon=signal.horizon,
            adoption_stage=signal.adoption,
            impact_on_role=signal.role_impact,
            impact_score=signal.impact_score,
            confidence=min(0.8, 0.45 + 0.3 * signal.relevance),
            evidence=signal.evidence[:2],
        )
        for signal in signals.signals[:6]
    ]


__all__ = ["FutureTrendsAgent"]
