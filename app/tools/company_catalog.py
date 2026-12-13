"""Curated company priors used to ground company intelligence.

Only publicly reported, stable interview *shapes* are encoded here — never
compensation claims or private facts. Everything is labelled as a prior and the
agent is instructed to treat it as a hypothesis to verify with the recruiter.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models.tools import CompanyPatternHint, CompanyResearch


@dataclass(frozen=True, slots=True)
class PatternSeed:
    round_name: str
    focus: str
    likely_format: str = "conversation"
    duration_minutes: int = 45


@dataclass(frozen=True, slots=True)
class CompanyArchetype:
    key: str
    names: tuple[str, ...]
    industry: str
    size_band: str
    product_focus: str
    values: tuple[str, ...]
    stack: tuple[str, ...]
    interview_style: str
    patterns: tuple[PatternSeed, ...]
    signals: tuple[str, ...] = ()


_LEADERSHIP_PRINCIPLES = PatternSeed(
    "Behavioral / Leadership Principles",
    "Ownership, customer obsession and bias for action, probed with STAR stories.",
    "behavioural interview",
    60,
)

COMPANIES: tuple[CompanyArchetype, ...] = (
    CompanyArchetype(
        key="google",
        names=("google", "alphabet", "google llc"),
        industry="Big Tech / Search, Cloud & AI",
        size_band="enterprise",
        product_focus="Search, Ads, Cloud, Android and AI research.",
        values=("user focus", "respect", "innovation", "scale", "rigour"),
        stack=("C++", "Java", "Python", "Go", "Kubernetes", "BigQuery", "TensorFlow"),
        interview_style="structured, committee-based, general cognitive ability",
        patterns=(
            PatternSeed("Recruiter screen", "Motivation, level calibration and timeline.", "call", 30),
            PatternSeed("Technical phone screen", "Algorithms and clean code in a shared editor.", "live coding", 45),
            PatternSeed("Coding onsite", "Problem solving, complexity analysis and testing habits.", "live coding", 45),
            PatternSeed("System design", "Design under scale with explicit trade-offs.", "whiteboard", 45),
            PatternSeed(
                "Behavioural / Googleyness", "Collaboration, ambiguity and user empathy.", "behavioural interview", 45
            ),
        ),
        signals=("Hiring committee review after the loop", "Peer coding interviews with equal weight"),
    ),
    CompanyArchetype(
        key="amazon",
        names=("amazon", "aws", "amazon web services"),
        industry="Big Tech / E-commerce & Cloud",
        size_band="enterprise",
        product_focus="E-commerce, AWS, logistics and devices.",
        values=("customer obsession", "ownership", "invent and simplify", "bias for action", "frugality"),
        stack=("Java", "Python", "Go", "AWS", "DynamoDB", "Kafka", "Kubernetes"),
        interview_style="Leadership-Principles-driven behavioural loop plus bar raiser",
        patterns=(
            PatternSeed("Online assessment", "Two coding tasks plus work-style survey.", "take-home assessment", 90),
            PatternSeed("Technical screen", "Coding with a strict complexity discussion.", "live coding", 60),
            PatternSeed(
                "Coding onsite", "Data structures and problem solving at production quality.", "live coding", 60
            ),
            PatternSeed("System design", "Scalable, operationally excellent service design.", "whiteboard", 60),
            _LEADERSHIP_PRINCIPLES,
            PatternSeed(
                "Bar raiser", "Independent interviewer protecting the hiring bar.", "behavioural interview", 60
            ),
        ),
        signals=("Every answer is expected to map to a Leadership Principle", "Bar raiser holds veto power"),
    ),
    CompanyArchetype(
        key="microsoft",
        names=("microsoft", "msft"),
        industry="Big Tech / Cloud & Productivity",
        size_band="enterprise",
        product_focus="Azure, Microsoft 365, developer platform and AI.",
        values=("growth mindset", "customer first", "inclusion", "one microsoft", "craft"),
        stack=("C#", ".NET", "TypeScript", "Azure", "Kubernetes", "Python"),
        interview_style="structured loop with emphasis on collaboration and growth mindset",
        patterns=(
            PatternSeed("Recruiter screen", "Role scope, level and motivation.", "call", 30),
            PatternSeed("Technical screen", "Coding plus design fundamentals.", "live coding", 45),
            PatternSeed("Coding onsite", "Problem solving and code quality.", "live coding", 60),
            PatternSeed("System design", "Service design with reliability and cost awareness.", "whiteboard", 60),
            PatternSeed(
                "Behavioural / values", "Collaboration, feedback and growth mindset.", "behavioural interview", 45
            ),
        ),
        signals=(
            "Interviewers are trained to assess collaboration signals",
            "Asks for specific examples of learning from failure",
        ),
    ),
    CompanyArchetype(
        key="meta",
        names=("meta", "facebook", "meta platforms"),
        industry="Big Tech / Social & AI",
        size_band="enterprise",
        product_focus="Social platforms, ads, VR/AR and AI infrastructure.",
        values=("move fast", "impact", "be bold", "focus on long-term value", "build awesome things"),
        stack=("Python", "C++", "React", "GraphQL", "PHP", "PyTorch"),
        interview_style="coding-heavy loop with explicit impact scoring",
        patterns=(
            PatternSeed("Recruiter screen", "Level and product-area matching.", "call", 30),
            PatternSeed("Coding screen", "Two algorithmic problems in 45 minutes.", "live coding", 45),
            PatternSeed("Coding onsite x2", "Speed and correctness on algorithmic problems.", "live coding", 45),
            PatternSeed("System design", "Product-scale design with data-model trade-offs.", "whiteboard", 45),
            PatternSeed(
                "Behavioural / impact",
                "Evidence of measurable impact and conflict resolution.",
                "behavioural interview",
                45,
            ),
        ),
        signals=("Coding volume per round is unusually high", "Impact narratives are expected to be quantified"),
    ),
    CompanyArchetype(
        key="stripe",
        names=("stripe",),
        industry="Fintech / Payments infrastructure",
        size_band="scaleup",
        product_focus="Payments, billing and financial infrastructure APIs.",
        values=("users first", "rigorous thinking", "move with urgency", "trust and transparency"),
        stack=("Ruby", "Go", "Java", "TypeScript", "React", "AWS", "Kafka"),
        interview_style="practical engineering with integration-style exercises",
        patterns=(
            PatternSeed("Recruiter screen", "Motivation and domain fit.", "call", 30),
            PatternSeed("Technical screen", "Practical coding in a realistic domain model.", "live coding", 60),
            PatternSeed(
                "Integration exercise", "Extend an existing codebase, not a toy problem.", "take-home / pairing", 90
            ),
            PatternSeed("System design", "Correctness, idempotency and money-safety trade-offs.", "whiteboard", 60),
            PatternSeed(
                "Values / collaboration",
                "Written communication and low-ego collaboration.",
                "behavioural interview",
                45,
            ),
        ),
        signals=("Expects production-grade error handling and API ergonomics", "Values clear writing"),
    ),
    CompanyArchetype(
        key="flipkart",
        names=("flipkart",),
        industry="E-commerce / Marketplace",
        size_band="enterprise",
        product_focus="Marketplace, supply chain and fintech at India scale.",
        values=("customer first", "ownership", "bias for action", "frugality", "audacity"),
        stack=("Java", "Kotlin", "Python", "Kafka", "Spark", "MySQL", "Redis"),
        interview_style="machine coding plus deep problem solving",
        patterns=(
            PatternSeed("Coding assessment", "Data structures and algorithms screen.", "online assessment", 90),
            PatternSeed("Machine coding", "Build a working system in 90 minutes with tests.", "machine coding", 90),
            PatternSeed("Problem solving", "Deep dive on trade-offs from the machine-coding round.", "discussion", 60),
            PatternSeed("Hiring manager", "Ownership, ambiguity and scale stories.", "behavioural interview", 45),
        ),
        signals=("Machine coding is the strongest signal in the loop", "Expects working code, not pseudocode"),
    ),
    CompanyArchetype(
        key="infosys",
        names=("infosys", "tcs", "tata consultancy services", "wipro", "accenture", "cognizant", "capgemini"),
        industry="IT services / Consulting",
        size_band="enterprise",
        product_focus="Enterprise delivery, consulting and managed services.",
        values=("client focus", "process discipline", "learning agility", "integrity"),
        stack=("Java", "Python", "SQL", "Azure", "AWS", "Spring Boot"),
        interview_style="structured service-company funnel: aptitude, technical, HR",
        patterns=(
            PatternSeed(
                "Aptitude / online test", "Quantitative, logical and verbal reasoning.", "online assessment", 60
            ),
            PatternSeed("Technical interview", "Fundamentals, projects and stack depth.", "conversation", 45),
            PatternSeed("Managerial round", "Delivery ownership and client communication.", "conversation", 30),
            PatternSeed("HR round", "Relocation, notice period and career intent.", "conversation", 20),
        ),
        signals=(
            "Project explanations matter more than algorithm puzzles",
            "Communication clarity is weighted heavily",
        ),
    ),
)

_INDEX: dict[str, CompanyArchetype] = {}
for _company in COMPANIES:
    for _name in _company.names:
        _INDEX[_name] = _company

_INDUSTRY_HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("bank", "pay", "fin", "capital", "credit", "invest"), "Fintech / Financial services"),
    (("health", "med", "clinic", "care", "pharma", "bio"), "Healthcare / Life sciences"),
    (("shop", "mart", "commerce", "retail", "store", "cart"), "E-commerce / Retail"),
    (("logistic", "deliver", "ship", "transport", "mobility"), "Logistics / Mobility"),
    (("ai", "lab", "intelligence", "data", "ml"), "AI / Data platforms"),
    (("cloud", "soft", "tech", "systems", "digital", "labs"), "Technology / SaaS"),
    (("consult", "services", "solution", "global"), "IT services / Consulting"),
)

_GENERIC_PATTERNS: tuple[PatternSeed, ...] = (
    PatternSeed("Recruiter screen", "Motivation, level and logistics.", "call", 30),
    PatternSeed("Hiring manager", "Role fit, ownership and delivery stories.", "conversation", 45),
    PatternSeed("Skills deep dive", "Hands-on depth in the core stack.", "technical discussion", 60),
    PatternSeed("System design / case", "Structured problem solving with trade-offs.", "whiteboard", 60),
    PatternSeed("Behavioural", "Collaboration, conflict and growth.", "behavioural interview", 45),
)

_SUFFIXES = re.compile(
    r"\b(inc|incorporated|ltd|limited|llc|plc|pvt|private|technologies|technology|solutions|"
    r"systems|labs|group|corp|corporation|gmbh|co)\b\.?",
    re.IGNORECASE,
)


def _normalise(name: str) -> str:
    cleaned = _SUFFIXES.sub(" ", name.lower())
    return re.sub(r"[^a-z0-9 ]+", " ", cleaned).strip()


def infer_industry(company: str) -> str:
    lowered = _normalise(company)
    for tokens, industry in _INDUSTRY_HINTS:
        if any(token in lowered for token in tokens):
            return industry
    return "Technology / General"


def lookup_company(company: str, *, role: str | None = None, industry: str | None = None) -> CompanyResearch:
    """Return curated priors when known, otherwise a clearly-labelled inference."""
    normalised = _normalise(company)
    archetype = _INDEX.get(normalised)
    if archetype is None:
        archetype = next(
            (value for key, value in _INDEX.items() if key in normalised and len(key) > 3),
            None,
        )

    if archetype is not None:
        return CompanyResearch(
            name=company.strip(),
            industry=industry or archetype.industry,
            size_band=archetype.size_band,
            product_focus=archetype.product_focus,
            culture_values=list(archetype.values),
            tech_stack=list(archetype.stack),
            interview_style=archetype.interview_style,
            patterns=[
                CompanyPatternHint(
                    round_name=seed.round_name,
                    focus=seed.focus,
                    likely_format=seed.likely_format,
                    duration_minutes=seed.duration_minutes,
                )
                for seed in archetype.patterns
            ],
            signals=list(archetype.signals),
            is_grounded=True,
            confidence=0.72,
            notes=[
                "Interview shapes are based on public reporting and may change; confirm the loop with your recruiter.",
                "Compensation bands are intentionally excluded from this prior.",
            ],
        )

    inferred_industry = industry or infer_industry(company)
    return CompanyResearch(
        name=company.strip(),
        industry=inferred_industry,
        size_band="unknown",
        product_focus=f"Inferred from name and industry ({inferred_industry}).",
        culture_values=["ownership", "collaboration", "customer focus", "learning"],
        tech_stack=[],
        interview_style="mixed / unspecified",
        patterns=[
            CompanyPatternHint(
                round_name=seed.round_name,
                focus=seed.focus,
                likely_format=seed.likely_format,
                duration_minutes=seed.duration_minutes,
            )
            for seed in _GENERIC_PATTERNS
        ],
        signals=[
            "No verified company profile is available; this is a generic technology-company loop.",
            f"Role context supplied: {role}." if role else "No role context supplied.",
        ],
        is_grounded=False,
        confidence=0.3,
        notes=[
            "Treat every detail as a hypothesis, not a fact.",
            "Ask the recruiter for the exact loop, format and evaluation rubric.",
        ],
    )


__all__ = ["COMPANIES", "CompanyArchetype", "infer_industry", "lookup_company"]
