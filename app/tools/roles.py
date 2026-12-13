"""Role requirement catalogue and deterministic gap maths.

Roles are described as weighted skill requirements with explicit
*alternatives* so a Java backend engineer is not penalised for "missing
Python", and a Vue developer is not penalised for "missing React".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

from app.models.resume import SkillLevel
from app.models.tools import RoleRequirements, RoleSkillRequirement
from app.services.text import unique_preserving_order
from app.tools.taxonomy import LEVEL_WEIGHT, normalize_skill

B, INT, A, E = (
    SkillLevel.BEGINNER,
    SkillLevel.INTERMEDIATE,
    SkillLevel.ADVANCED,
    SkillLevel.EXPERT,
)

SENIORITY_YEARS: dict[str, float] = {
    "junior": 1.0,
    "mid": 3.0,
    "senior": 6.0,
    "staff": 9.0,
    "principal": 12.0,
}

_LEVEL_ORDER = [B, INT, A, E]


@dataclass(frozen=True, slots=True)
class Req:
    skill: str
    level: SkillLevel = A
    weight: float = 1.5
    alternatives: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class RoleSpec:
    key: str
    title: str
    aliases: tuple[str, ...]
    summary: str
    skills: tuple[Req, ...]
    keywords: tuple[str, ...] = ()
    demand: str = "high"
    salary_band: str = ""
    hiring_bar: str = ""
    domain: str = "technology"
    related_roles: tuple[str, ...] = field(default=())


# fmt: off
ROLES: tuple[RoleSpec, ...] = (
    RoleSpec(
        key="ai_ml_engineer",
        title="AI / ML Engineer",
        aliases=("machine learning engineer", "ml engineer", "ai engineer", "applied scientist", "genai engineer", "llm engineer"),
        summary="Builds, evaluates and ships machine-learning and LLM systems in production.",
        skills=(
            Req("Python", E, 3.0),
            Req("Machine Learning", E, 3.0),
            Req("Deep Learning", A, 2.5),
            Req("PyTorch", A, 2.5, ("TensorFlow",)),
            Req("LLMs", A, 3.0),
            Req("RAG", A, 2.0, ("Embeddings",)),
            Req("Model Evaluation", A, 2.0),
            Req("MLOps", A, 2.0, ("Docker", "CI/CD")),
            Req("Transformers", A, 1.5, ("Hugging Face",)),
            Req("SQL", INT, 1.5),
            Req("Docker", INT, 1.5),
            Req("System Design", INT, 1.5),
            Req("FastAPI", INT, 1.0, ("Flask", "Django")),
        ),
        keywords=("machine learning", "llm", "rag", "pytorch", "evaluation", "inference", "embeddings", "agents"),
        salary_band="$130k-$190k (US mid-level base, heuristic)",
        hiring_bar="Strong ML fundamentals + one shipped production system + evaluation discipline.",
        related_roles=("data_scientist", "mlops_engineer", "backend_engineer"),
    ),
    RoleSpec(
        key="data_scientist",
        title="Data Scientist",
        aliases=("ds", "applied data scientist", "decision scientist", "product data scientist"),
        summary="Turns data into decisions with statistics, experimentation and modelling.",
        skills=(
            Req("Python", E, 3.0),
            Req("SQL", A, 2.5),
            Req("Statistics", A, 3.0),
            Req("Pandas", A, 2.5),
            Req("Machine Learning", A, 2.5),
            Req("scikit-learn", A, 2.0),
            Req("A/B Testing", INT, 1.5),
            Req("Data Visualization", INT, 1.5, ("Tableau", "Power BI")),
            Req("Feature Engineering", A, 1.5),
            Req("Product Analytics", INT, 1.0),
            Req("Communication", A, 1.5),
            Req("NumPy", INT, 1.0),
        ),
        keywords=("experimentation", "statistical", "a/b", "regression", "causal", "dashboard", "forecast"),
        salary_band="$115k-$165k (US mid-level base, heuristic)",
        hiring_bar="Statistical rigour, SQL fluency and business framing of results.",
        related_roles=("ai_ml_engineer", "data_engineer", "product_manager"),
    ),
    RoleSpec(
        key="mlops_engineer",
        title="MLOps / Platform ML Engineer",
        aliases=("ml platform engineer", "machine learning infrastructure", "ml infrastructure engineer"),
        summary="Operationalises models: serving, monitoring, reproducibility and cost.",
        skills=(
            Req("Python", A, 2.5),
            Req("MLOps", E, 3.0),
            Req("Docker", A, 2.5),
            Req("Kubernetes", A, 2.5),
            Req("CI/CD", A, 2.5),
            Req("AWS", A, 2.0, ("GCP", "Azure")),
            Req("Terraform", INT, 1.5),
            Req("Model Evaluation", A, 2.0),
            Req("Observability", INT, 1.5),
            Req("Linux", INT, 1.0),
            Req("SQL", INT, 1.0),
            Req("vLLM", INT, 1.0),
        ),
        keywords=("model serving", "pipeline", "monitoring", "reproducibility", "gpu", "autoscaling", "feature store"),
        salary_band="$125k-$180k (US mid-level base, heuristic)",
        hiring_bar="Production operations depth plus an understanding of ML failure modes.",
        related_roles=("ai_ml_engineer", "devops_engineer", "cloud_architect"),
    ),
    RoleSpec(
        key="backend_engineer",
        title="Backend Engineer",
        aliases=("backend developer", "server engineer", "api engineer", "software engineer backend", "python backend engineer", "java backend engineer"),
        summary="Designs and operates APIs, services and data flows behind the product.",
        skills=(
            Req("Python", A, 2.5, ("Java", "Go", "Node.js", "C#", "Ruby")),
            Req("REST APIs", A, 2.5, ("GraphQL", "gRPC")),
            Req("SQL", A, 2.5),
            Req("PostgreSQL", INT, 2.0, ("MySQL", "MongoDB")),
            Req("System Design", INT, 2.0),
            Req("Docker", INT, 1.5),
            Req("Testing", INT, 1.5),
            Req("Git", INT, 1.5),
            Req("Microservices", INT, 1.5),
            Req("Caching", INT, 1.0, ("Redis",)),
            Req("CI/CD", INT, 1.0),
            Req("Kafka", INT, 1.0, ("RabbitMQ",)),
        ),
        keywords=("api", "service", "latency", "throughput", "database", "queue", "distributed", "reliability"),
        salary_band="$110k-$160k (US mid-level base, heuristic)",
        hiring_bar="Correctness under failure, API design and pragmatic system design.",
        related_roles=("fullstack_engineer", "devops_engineer", "ai_ml_engineer"),
    ),
    RoleSpec(
        key="frontend_engineer",
        title="Frontend Engineer",
        aliases=("frontend developer", "front-end engineer", "ui engineer", "web engineer", "react developer"),
        summary="Builds accessible, performant interfaces and design systems.",
        skills=(
            Req("JavaScript", A, 3.0, ("TypeScript",)),
            Req("TypeScript", A, 2.5, ("JavaScript",)),
            Req("React", A, 3.0, ("Vue.js", "Angular", "Svelte")),
            Req("HTML/CSS", A, 2.5),
            Req("REST APIs", INT, 1.5),
            Req("Testing", INT, 1.5, ("Jest",)),
            Req("Git", INT, 1.0),
            Req("Accessibility", INT, 1.0),
            Req("Next.js", INT, 1.0, ("Svelte",)),
            Req("Performance Optimization", INT, 1.0),
        ),
        keywords=("component", "responsive", "accessibility", "bundle", "design system", "state management", "web vitals"),
        salary_band="$100k-$150k (US mid-level base, heuristic)",
        hiring_bar="Craft, component architecture and measurable UX performance.",
        related_roles=("fullstack_engineer", "mobile_engineer", "product_manager"),
    ),
    RoleSpec(
        key="fullstack_engineer",
        title="Full-Stack Engineer",
        aliases=("full stack engineer", "fullstack developer", "full-stack developer", "product engineer"),
        summary="Owns features end to end across UI, API and data.",
        skills=(
            Req("TypeScript", A, 2.5, ("JavaScript",)),
            Req("React", A, 2.5, ("Vue.js", "Angular", "Next.js")),
            Req("Python", INT, 2.0, ("Node.js", "Java", "Go")),
            Req("REST APIs", A, 2.0),
            Req("SQL", INT, 1.5),
            Req("PostgreSQL", INT, 1.5, ("MySQL", "MongoDB")),
            Req("Docker", INT, 1.0),
            Req("Testing", INT, 1.0),
            Req("System Design", INT, 1.0),
            Req("CI/CD", INT, 1.0),
        ),
        keywords=("end-to-end", "feature", "ship", "frontend", "backend", "database", "ownership"),
        salary_band="$105k-$155k (US mid-level base, heuristic)",
        hiring_bar="Breadth with at least one area of genuine depth.",
        related_roles=("frontend_engineer", "backend_engineer", "product_manager"),
    ),
    RoleSpec(
        key="data_engineer",
        title="Data Engineer",
        aliases=("analytics engineer", "etl developer", "data platform engineer", "big data engineer"),
        summary="Builds reliable pipelines, models and warehouse foundations.",
        skills=(
            Req("SQL", E, 3.0),
            Req("Python", A, 2.5, ("Scala", "Java")),
            Req("ETL", A, 3.0, ("Data Modeling",)),
            Req("Airflow", A, 2.5, ("dbt",)),
            Req("Apache Spark", A, 2.0, ("Databricks",)),
            Req("Data Modeling", A, 2.5),
            Req("Data Warehousing", A, 2.0, ("Snowflake", "BigQuery", "Databricks")),
            Req("Docker", INT, 1.0),
            Req("AWS", INT, 1.0, ("GCP", "Azure")),
            Req("Testing", INT, 1.0),
        ),
        keywords=("pipeline", "warehouse", "orchestration", "data quality", "idempotent", "schema", "batch", "streaming"),
        salary_band="$110k-$160k (US mid-level base, heuristic)",
        hiring_bar="Data modelling judgement and operability of pipelines.",
        related_roles=("data_scientist", "backend_engineer", "mlops_engineer"),
    ),
    RoleSpec(
        key="devops_engineer",
        title="DevOps / SRE",
        aliases=("devops engineer", "sre", "site reliability engineer", "platform engineer", "infrastructure engineer"),
        summary="Makes delivery fast and systems reliable through automation.",
        skills=(
            Req("Linux", A, 2.5),
            Req("CI/CD", A, 3.0),
            Req("Docker", A, 2.5),
            Req("Kubernetes", A, 3.0),
            Req("Terraform", A, 2.5),
            Req("AWS", A, 2.5, ("GCP", "Azure")),
            Req("Bash", A, 1.5),
            Req("Observability", A, 2.0),
            Req("Networking", INT, 1.5),
            Req("Incident Response", INT, 1.5),
            Req("Python", INT, 1.5),
        ),
        keywords=("automation", "infrastructure", "reliability", "on-call", "terraform", "pipeline", "slo"),
        salary_band="$115k-$170k (US mid-level base, heuristic)",
        hiring_bar="Operational maturity: blast radius, rollback and observability by default.",
        related_roles=("cloud_architect", "backend_engineer", "mlops_engineer"),
    ),
    RoleSpec(
        key="cloud_architect",
        title="Cloud / Solutions Architect",
        aliases=("cloud architect", "solutions architect", "staff engineer", "principal engineer", "platform architect"),
        summary="Sets technical direction for scalable, secure cloud systems.",
        skills=(
            Req("Cloud Architecture", E, 3.0, ("System Design",)),
            Req("AWS", A, 2.5, ("Azure", "GCP")),
            Req("System Design", A, 3.0),
            Req("Terraform", A, 2.0),
            Req("Kubernetes", A, 2.0),
            Req("Networking", A, 2.0),
            Req("Security", A, 2.0),
            Req("Microservices", A, 1.5),
            Req("Observability", INT, 1.5, ("FinOps",)),
            Req("Communication", A, 2.0),
        ),
        keywords=("architecture", "scalability", "cost", "multi-region", "trade-off", "migration", "governance"),
        salary_band="$140k-$200k (US senior base, heuristic)",
        hiring_bar="Judgement under constraints and influence without authority.",
        related_roles=("devops_engineer", "backend_engineer", "engineering_manager"),
    ),
    RoleSpec(
        key="security_engineer",
        title="Security Engineer",
        aliases=("appsec engineer", "application security", "security analyst", "product security engineer"),
        summary="Finds and fixes risk across code, infrastructure and identity.",
        skills=(
            Req("Security", E, 3.0),
            Req("OWASP", A, 2.5),
            Req("OAuth", A, 2.0),
            Req("Networking", A, 2.0),
            Req("Linux", INT, 1.5),
            Req("Python", INT, 1.5, ("Go", "Bash")),
            Req("AWS", INT, 1.5, ("Azure", "GCP")),
            Req("Incident Response", INT, 1.5),
            Req("Docker", INT, 1.0),
            Req("Communication", A, 1.0),
        ),
        keywords=("threat model", "vulnerability", "exploit", "least privilege", "encryption", "supply chain", "zero trust"),
        salary_band="$120k-$175k (US mid-level base, heuristic)",
        hiring_bar="Adversarial thinking plus clear, risk-ranked remediation.",
        related_roles=("devops_engineer", "cloud_architect", "backend_engineer"),
    ),
    RoleSpec(
        key="mobile_engineer",
        title="Mobile Engineer",
        aliases=("android engineer", "ios engineer", "mobile developer", "react native engineer"),
        summary="Builds and ships performant native or cross-platform apps.",
        skills=(
            Req("Mobile Development", A, 3.0),
            Req("Kotlin", A, 2.5, ("Swift",)),
            Req("Swift", A, 2.5, ("Kotlin",)),
            Req("React Native", INT, 2.0, ("Flutter",)),
            Req("TypeScript", INT, 1.5, ("JavaScript",)),
            Req("REST APIs", INT, 1.5),
            Req("Testing", INT, 1.0),
            Req("CI/CD", INT, 1.0),
            Req("Caching", INT, 1.0),
        ),
        keywords=("app", "offline", "latency", "release", "crash", "battery", "responsive", "store"),
        salary_band="$105k-$155k (US mid-level base, heuristic)",
        hiring_bar="Craft, lifecycle discipline and real-device performance awareness.",
        related_roles=("frontend_engineer", "fullstack_engineer"),
    ),
    RoleSpec(
        key="product_manager",
        title="Product Manager",
        aliases=("pm", "technical product manager", "product owner", "product lead"),
        summary="Finds the valuable problem and drives the smallest shippable solution.",
        skills=(
            Req("Product Thinking", E, 3.0),
            Req("Stakeholder Management", A, 2.5),
            Req("Communication", A, 2.5),
            Req("A/B Testing", INT, 1.5, ("Product Analytics",)),
            Req("SQL", INT, 1.5),
            Req("Agile/Scrum", INT, 1.5),
            Req("Technical Writing", INT, 1.5),
            Req("Leadership", INT, 1.5),
            Req("Data Visualization", INT, 1.0),
            Req("Machine Learning", B, 0.8),
        ),
        keywords=("roadmap", "discovery", "metric", "north star", "trade-off", "requirements", "launch", "experiment"),
        salary_band="$120k-$170k (US mid-level base, heuristic)",
        hiring_bar="Evidence-based prioritisation and crisp written thinking.",
        related_roles=("data_scientist", "engineering_manager", "fullstack_engineer"),
    ),
    RoleSpec(
        key="engineering_manager",
        title="Engineering Manager",
        aliases=("em", "engineering lead", "team lead", "head of engineering", "director of engineering"),
        summary="Builds teams and delivery systems that compound.",
        skills=(
            Req("Leadership", E, 3.0),
            Req("Mentoring", A, 2.5),
            Req("Stakeholder Management", A, 2.5),
            Req("Communication", A, 2.5),
            Req("System Design", INT, 1.5),
            Req("Agile/Scrum", A, 1.5),
            Req("Technical Writing", A, 1.5),
            Req("Ownership", A, 1.5),
            Req("Code Review", INT, 1.0),
            Req("Hiring", INT, 1.0),
        ),
        keywords=("team", "hiring", "performance", "delivery", "mentorship", "roadmap", "incident", "strategy"),
        salary_band="$150k-$210k (US senior base, heuristic)",
        hiring_bar="Concrete people outcomes and delivery judgement, not process theatre.",
        related_roles=("cloud_architect", "product_manager"),
    ),
)
# fmt: on

_BY_KEY = {role.key: role for role in ROLES}


@lru_cache(maxsize=1)
def _alias_index() -> dict[str, RoleSpec]:
    index: dict[str, RoleSpec] = {}
    for role in ROLES:
        index[role.key] = role
        index[role.title.lower()] = role
        for alias in role.aliases:
            index[alias.lower()] = role
    return index


def _tokens(value: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9+#.]+", value.lower()) if len(token) > 1}


def detect_seniority(value: str, default: str = "mid") -> str:
    lowered = value.lower()
    for level in ("principal", "staff", "senior", "junior", "lead"):
        if re.search(rf"(?<![\w]){level}(?![\w])", lowered):
            return "staff" if level in {"staff", "lead"} else level
    if re.search(r"\b(sr|jr)\.?\b", lowered):
        return "senior" if "sr" in lowered else "junior"
    return default
    return default


def resolve_role(query: str) -> tuple[RoleSpec, float]:
    """Resolve free-text role input to a catalogue entry.

    Returns the best role and a confidence in ``[0, 1]``. Falls back to a
    generic specification built from recognised skills.
    """
    cleaned = query.strip().lower()
    index = _alias_index()
    if cleaned in index:
        return index[cleaned], 1.0

    query_tokens = _tokens(cleaned)
    if not query_tokens:
        return _generic_role(query), 0.25

    best: RoleSpec | None = None
    best_score = 0.0
    for role in ROLES:
        candidates = (role.title, *role.aliases, *role.keywords)
        for candidate in candidates:
            candidate_tokens = _tokens(candidate)
            if not candidate_tokens:
                continue
            overlap = len(query_tokens & candidate_tokens) / len(query_tokens | candidate_tokens)
            if overlap > best_score:
                best_score = overlap
                best = role

    if best is not None and best_score >= 0.2:
        return best, min(1.0, best_score + 0.35)
    return _generic_role(query), min(0.35, best_score)


def _generic_role(query: str) -> RoleSpec:
    from app.tools.taxonomy import detect_skills

    detected = [str(item["name"]) for item in detect_skills(query)]
    base = ["Python", "SQL", "Git", "Communication", "Problem Solving"]
    skills = tuple(Req(name, A, 2.0) for name in unique_preserving_order([*detected, *base])[:12])
    return RoleSpec(
        key="generic",
        title=query.strip().title() or "Target Role",
        aliases=(),
        summary="Generic specification derived from the requested title.",
        skills=skills,
        keywords=tuple(detected[:10]),
        hiring_bar="Role not in the curated catalogue; requirements are inferred.",
    )


def _adjust_level(level: SkillLevel, seniority: str) -> SkillLevel:
    index = _LEVEL_ORDER.index(level)
    if seniority == "junior":
        index = max(0, index - 1)
    elif seniority in {"staff", "principal"}:
        index = min(len(_LEVEL_ORDER) - 1, index + 1)
    return _LEVEL_ORDER[index]


def role_requirements(query: str, *, seniority: str | None = None) -> RoleRequirements:
    spec, confidence = resolve_role(query)
    resolved_seniority = seniority or detect_seniority(query)
    requirements = [
        RoleSkillRequirement(
            skill=req.skill,
            required_level=_adjust_level(req.level, resolved_seniority),
            weight=req.weight,
            alternatives=list(req.alternatives),
        )
        for req in spec.skills
    ]
    return RoleRequirements(
        role=query,
        canonical_role=spec.title,
        seniority=resolved_seniority,
        min_years=SENIORITY_YEARS.get(resolved_seniority, 3.0),
        required=requirements,
        keywords=list(dict.fromkeys([*spec.keywords, *(req.skill for req in spec.skills)])),
        confidence=confidence,
        alternatives=[_BY_KEY[key].title for key in spec.related_roles if key in _BY_KEY],
        notes=[] if confidence >= 0.6 else [f"Interpreted '{query}' as '{spec.title}'."],
    )


def role_outlook(query: str) -> tuple[RoleSpec, str, str, str, str]:
    """Return (spec, demand, salary_band, hiring_bar, summary)."""
    spec, _ = resolve_role(query)
    return spec, spec.demand, spec.salary_band, spec.hiring_bar, spec.summary


def requirement_matches(
    requirement: RoleSkillRequirement, candidate_skills: dict[str, SkillLevel]
) -> tuple[str | None, SkillLevel | None]:
    """Return the matched skill name and candidate level, honouring alternatives."""
    options = [requirement.skill, *requirement.alternatives]
    for option in options:
        canonical = normalize_skill(option) or option
        level = candidate_skills.get(canonical) or candidate_skills.get(option)
        if level is not None:
            return canonical, level
    return None, None


def recommend_roles(skills: list[str] | set[str], *, limit: int = 3) -> list[str]:
    """Rank catalogue roles by skill overlap (used as a deterministic fallback)."""
    names = set(skills)
    if not names:
        return []
    scored: list[tuple[float, str]] = []
    for role in ROLES:
        required = {req.skill for req in role.skills}
        overlap = len(names & required) / max(1, len(required))
        if overlap > 0.15:
            scored.append((overlap, role.title))
    scored.sort(reverse=True)
    return [title for _, title in scored[:limit]]


def gap_score(requirement: RoleSkillRequirement, candidate_level: SkillLevel | None) -> float:
    """Weighted shortfall in ``[0, weight * 3]``."""
    if candidate_level is None:
        missing_levels = LEVEL_WEIGHT[_adjust_level(requirement.required_level, "mid")]
        return requirement.weight * missing_levels
    delta = max(0, LEVEL_WEIGHT[requirement.required_level] - LEVEL_WEIGHT[candidate_level])
    return requirement.weight * delta


__all__ = [
    "ROLES",
    "SENIORITY_YEARS",
    "Req",
    "RoleSpec",
    "detect_seniority",
    "gap_score",
    "recommend_roles",
    "requirement_matches",
    "resolve_role",
    "role_outlook",
    "role_requirements",
]
