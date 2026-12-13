"""Knowledge-grounding tools: skills, roles, markets, companies and trends."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.tools import (
    CompanyResearch,
    MarketOutlook,
    RoleRequirements,
    SkillDetection,
    TrendSignalSet,
)
from app.tools.base import BaseTool, ToolContext
from app.tools.company_catalog import lookup_company
from app.tools.roles import role_outlook, role_requirements
from app.tools.taxonomy import detect_skills, normalize_skill
from app.tools.trend_catalog import select_trends


class SkillNormalizerInput(BaseModel):
    text: str = ""
    extra_skills: list[str] = Field(default_factory=list)


class SkillNormalizerTool(BaseTool):
    name = "skill_normalizer"
    description = (
        "Detect and canonicalise skills in free text against a curated taxonomy, "
        "returning mention counts and supporting evidence."
    )
    tags = frozenset({"knowledge", "resume", "skills"})
    input_model = SkillNormalizerInput

    def should_run(self, context: ToolContext) -> tuple[bool, str | None]:
        if not context.get("text") and not context.get("skills"):
            return False, "no text or explicit skills supplied"
        return True, None

    def build_input(self, context: ToolContext) -> SkillNormalizerInput:
        return SkillNormalizerInput(
            text=str(context.get("text") or ""),
            extra_skills=[str(skill) for skill in (context.get("skills") or [])],
        )

    async def run(self, payload: SkillNormalizerInput) -> SkillDetection:
        detected = detect_skills(payload.text)
        by_name = {str(item["name"]): item for item in detected}
        unknown: list[str] = []

        for raw in payload.extra_skills:
            canonical = normalize_skill(raw)
            if canonical is None:
                unknown.append(raw.strip())
                continue
            if canonical not in by_name:
                from app.tools.taxonomy import skill_definition

                definition = skill_definition(canonical)
                by_name[canonical] = {
                    "name": canonical,
                    "category": definition.category if definition else "tooling",
                    "mentions": 1,
                    "demand": definition.demand if definition else 5.0,
                    "evidence": f"Listed explicitly: {raw.strip()}",
                }

        from app.models.tools import DetectedSkill

        skills = [
            DetectedSkill(
                name=str(item["name"]),
                category=item["category"],
                mentions=int(item["mentions"]),
                demand=float(item["demand"]),
                evidence=str(item["evidence"]),
            )
            for item in sorted(
                by_name.values(), key=lambda value: (int(value["mentions"]), float(value["demand"])), reverse=True
            )
        ]
        return SkillDetection(
            skills=skills,
            unknown_terms=sorted(set(unknown)),
            text_length=len(payload.text),
        )


class RoleRequirementsInput(BaseModel):
    role: str
    seniority: str | None = None


class RoleRequirementsTool(BaseTool):
    name = "role_requirements"
    description = (
        "Resolve a free-text role into canonical, weighted skill requirements with "
        "acceptable alternatives and expected years of experience."
    )
    tags = frozenset({"knowledge", "career", "roles"})
    input_model = RoleRequirementsInput

    def build_input(self, context: ToolContext) -> RoleRequirementsInput:
        return RoleRequirementsInput(
            role=str(context.require("target_role")),
            seniority=context.get("seniority"),
        )

    async def run(self, payload: RoleRequirementsInput) -> RoleRequirements:
        return role_requirements(payload.role, seniority=payload.seniority)


class MarketOutlookInput(BaseModel):
    role: str


class MarketOutlookTool(BaseTool):
    name = "market_outlook"
    description = "Provide heuristic demand, hiring-bar and compensation context for a role."
    tags = frozenset({"knowledge", "career", "market"})
    input_model = MarketOutlookInput

    def build_input(self, context: ToolContext) -> MarketOutlookInput:
        return MarketOutlookInput(role=str(context.require("target_role")))

    async def run(self, payload: MarketOutlookInput) -> MarketOutlook:
        spec, demand, salary_band, hiring_bar, summary = role_outlook(payload.role)
        return MarketOutlook(
            role=spec.title,
            demand=demand,
            salary_band=salary_band or None,
            hiring_bar=hiring_bar or summary,
            notes=[
                "Compensation is a heuristic band, not a live market quote.",
                f"Role summary: {summary}",
            ],
            is_heuristic=True,
        )


class CompanyResearchInput(BaseModel):
    company: str
    role: str | None = None
    industry: str | None = None


class CompanyResearchTool(BaseTool):
    name = "company_research"
    description = (
        "Return curated priors about a company's interview loop and engineering "
        "culture, explicitly marked as grounded or inferred."
    )
    tags = frozenset({"knowledge", "company"})
    input_model = CompanyResearchInput

    def build_input(self, context: ToolContext) -> CompanyResearchInput:
        return CompanyResearchInput(
            company=str(context.require("company")),
            role=context.get("target_role") or context.get("role"),
            industry=context.get("industry"),
        )

    async def run(self, payload: CompanyResearchInput) -> CompanyResearch:
        return lookup_company(payload.company, role=payload.role, industry=payload.industry)


class TrendSignalsInput(BaseModel):
    role: str
    industry: str | None = None


class TrendSignalsTool(BaseTool):
    name = "trend_signals"
    description = (
        "Retrieve curated, role-relevant technology trend signals with horizons and "
        "adoption stages to ground forecasting."
    )
    tags = frozenset({"knowledge", "trends", "career"})
    input_model = TrendSignalsInput

    def build_input(self, context: ToolContext) -> TrendSignalsInput:
        return TrendSignalsInput(
            role=str(context.require("target_role")),
            industry=context.get("industry"),
        )

    async def run(self, payload: TrendSignalsInput) -> TrendSignalSet:
        return select_trends(payload.role, industry=payload.industry)


__all__ = [
    "CompanyResearchTool",
    "MarketOutlookTool",
    "RoleRequirementsTool",
    "SkillNormalizerTool",
    "TrendSignalsTool",
]
