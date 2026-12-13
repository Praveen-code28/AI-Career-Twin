"""Curated technology trend signals.

These are *priors*, not forecasts. Each signal carries its horizon, adoption
stage and an honest description of the evidence so the Future Trends agent can
reason instead of inventing statistics.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.tools import TrendSignal, TrendSignalSet
from app.tools.roles import resolve_role


@dataclass(frozen=True, slots=True)
class TrendSeed:
    name: str
    category: str
    horizon: str
    adoption: str
    impact: float
    tags: tuple[str, ...]
    role_impact: str
    evidence: tuple[str, ...]


TRENDS: tuple[TrendSeed, ...] = (
    TrendSeed(
        "Agentic AI systems in production",
        "technology",
        "6-18 months",
        "early",
        9.4,
        ("ai", "ml", "backend", "platform", "engineering"),
        "Expect design questions on tool use, state, retries, guardrails and human-in-the-loop.",
        (
            "Framework ecosystems (LangGraph, agent SDKs) are standardising orchestration primitives",
            "Enterprises are moving from chat assistants to bounded task agents",
        ),
    ),
    TrendSeed(
        "Evaluation-driven LLM development",
        "practice",
        "6-18 months",
        "early",
        9.0,
        ("ai", "ml", "data", "quality"),
        "Candidates are increasingly asked how they measure quality, not just how they prompt.",
        (
            "Eval harnesses and golden datasets are becoming part of CI",
            "Regression tests for prompts and RAG are a recurring production requirement",
        ),
    ),
    TrendSeed(
        "Context engineering over prompt tricks",
        "practice",
        "12-24 months",
        "growing",
        8.6,
        ("ai", "ml", "data", "backend"),
        "RAG questions now probe retrieval quality, chunking, reranking and citation faithfulness.",
        (
            "Vector search is commoditised; retrieval quality is the differentiator",
            "Context budgeting and grounding are recurring production failure modes",
        ),
    ),
    TrendSeed(
        "Small models and on-device inference",
        "technology",
        "12-24 months",
        "early",
        7.8,
        ("ai", "ml", "mobile", "frontend"),
        "Cost, latency and privacy pressure makes 3B-14B models a credible default.",
        (
            "Quantised local models are viable on laptops and phones",
            "Routing between small and large models is a cost-control pattern",
        ),
    ),
    TrendSeed(
        "Inference cost optimisation",
        "market",
        "6-18 months",
        "growing",
        8.2,
        ("ai", "ml", "platform", "devops", "cloud"),
        "GPU efficiency, batching, KV-cache and quantisation questions are now fair game.",
        (
            "vLLM-style serving and token accounting appear in platform roles",
            "FinOps now includes per-token unit economics",
        ),
    ),
    TrendSeed(
        "AI governance and model risk",
        "market",
        "12-36 months",
        "early",
        8.4,
        ("ai", "ml", "security", "product", "leadership"),
        "Regulated industries expect evidence of evaluation, logging and human oversight.",
        (
            "The EU AI Act and sector regulators are pushing documented model risk controls",
            "Model cards, data lineage and audit trails are becoming procurement requirements",
        ),
    ),
    TrendSeed(
        "Platform engineering and internal developer platforms",
        "practice",
        "12-24 months",
        "growing",
        7.9,
        ("platform", "devops", "backend", "cloud"),
        "Golden paths, self-service environments and paved roads replace ticket-driven ops.",
        (
            "Teams are consolidating CI/CD, environments and observability into platforms",
            "Developer experience is measured like a product",
        ),
    ),
    TrendSeed(
        "OpenTelemetry as the observability default",
        "technology",
        "12-24 months",
        "growing",
        7.4,
        ("devops", "platform", "backend", "sre"),
        "Vendor-neutral tracing and metrics literacy is increasingly assumed.",
        (
            "OTel semantic conventions are spreading across languages",
            "LLM traces are being modelled as spans with token attributes",
        ),
    ),
    TrendSeed(
        "Data contracts and lakehouse governance",
        "practice",
        "12-24 months",
        "growing",
        7.6,
        ("data", "backend", "platform"),
        "Pipeline questions shift from 'does it run' to 'who owns this schema and its SLAs'.",
        (
            "Schema evolution and freshness SLAs are standard interview probes",
            "Lakehouse table formats are consolidating around open specifications",
        ),
    ),
    TrendSeed(
        "Streaming-first data architectures",
        "technology",
        "12-24 months",
        "growing",
        7.3,
        ("data", "backend", "platform"),
        "Event-driven design and exactly-once semantics remain strong differentiators.",
        (
            "Kafka-style logs are used for product telemetry and AI feature freshness",
            "Backpressure and replay are common design questions",
        ),
    ),
    TrendSeed(
        "Software supply-chain security",
        "market",
        "6-18 months",
        "growing",
        8.0,
        ("security", "devops", "platform", "backend"),
        "SBOMs, provenance and dependency policy are moving from compliance to engineering.",
        (
            "Build provenance and signed artefacts are appearing in enterprise baselines",
            "Dependency confusion and secret leakage remain top incident causes",
        ),
    ),
    TrendSeed(
        "Cloud cost-aware architecture",
        "market",
        "6-18 months",
        "mainstream",
        7.0,
        ("cloud", "platform", "devops", "leadership"),
        "Design reviews increasingly include unit cost, not just latency and availability.",
        (
            "FinOps practices are folding into architecture decisions",
            "Multi-region designs are challenged on cost/benefit",
        ),
    ),
    TrendSeed(
        "Edge and serverless compute",
        "technology",
        "12-36 months",
        "early",
        6.8,
        ("frontend", "cloud", "platform", "web"),
        "Latency-sensitive and personalised experiences push logic closer to users.",
        (
            "Edge runtimes are maturing beyond static asset delivery",
            "Cold-start and consistency trade-offs are common probes",
        ),
    ),
    TrendSeed(
        "React Server Components and full-stack frameworks",
        "technology",
        "12-24 months",
        "growing",
        7.2,
        ("frontend", "web", "fullstack", "product"),
        "The server/client boundary is a real architectural decision, not a syntax detail.",
        (
            "Next.js-style frameworks are defaulting to server-first rendering",
            "Streaming and partial hydration change performance conversations",
        ),
    ),
    TrendSeed(
        "AI-assisted software engineering",
        "practice",
        "0-12 months",
        "mainstream",
        8.8,
        ("engineering", "backend", "frontend", "platform", "data"),
        "Reviewing, constraining and verifying generated code is a new core skill.",
        (
            "Code assistants are standard in professional workflows",
            "Interviewers probe judgement about when not to trust generated code",
        ),
    ),
    TrendSeed(
        "Privacy engineering and data residency",
        "market",
        "12-36 months",
        "growing",
        6.9,
        ("security", "data", "cloud", "product"),
        "Data minimisation, retention and regionalisation are design constraints now.",
        (
            "Regional data residency requirements are spreading",
            "PII handling and retention policies are routine audit items",
        ),
    ),
    TrendSeed(
        "Product experimentation as infrastructure",
        "practice",
        "12-24 months",
        "growing",
        6.6,
        ("product", "data", "frontend"),
        "Feature flags, guardrail metrics and causal reading of results are expected.",
        (
            "Experimentation platforms are standard in product-led companies",
            "Interviewers probe metric interpretation, not just test setup",
        ),
    ),
    TrendSeed(
        "Multi-cloud portability and exit strategy",
        "market",
        "12-36 months",
        "early",
        5.8,
        ("cloud", "platform", "leadership"),
        "Lock-in awareness and portability trade-offs surface in architecture rounds.",
        (
            "Regulatory and commercial pressure is increasing portability requirements",
            "Managed-service depth vs portability is a recurring trade-off",
        ),
    ),
)


def _role_tags(role: str) -> set[str]:
    spec, _ = resolve_role(role)
    title = spec.title.lower()
    tags: set[str] = {"engineering"}
    mapping = {
        "ai": ("ai", "ml"),
        "ml": ("ai", "ml"),
        "data scientist": ("data", "ai", "product"),
        "data engineer": ("data", "backend", "platform"),
        "backend": ("backend", "platform", "distributed"),
        "frontend": ("frontend", "web", "product"),
        "full-stack": ("frontend", "backend", "product", "web"),
        "devops": ("devops", "platform", "cloud", "sre"),
        "sre": ("devops", "platform", "sre", "backend"),
        "cloud": ("cloud", "platform", "devops"),
        "security": ("security", "devops", "platform"),
        "mobile": ("mobile", "frontend", "web"),
        "product manager": ("product", "data", "leadership"),
        "engineering manager": ("leadership", "platform", "product"),
    }
    for needle, values in mapping.items():
        if needle in title:
            tags.update(values)
    return tags


def select_trends(role: str, *, industry: str | None = None, limit: int = 8) -> TrendSignalSet:
    tags = _role_tags(role)
    if industry:
        lowered = industry.lower()
        if any(word in lowered for word in ("fin", "bank", "pay", "insur")):
            tags.update({"security", "data"})
        if any(word in lowered for word in ("health", "med", "bio")):
            tags.update({"security", "data", "product"})
        if any(word in lowered for word in ("ecommerce", "retail", "commerce")):
            tags.update({"product", "data", "frontend"})

    scored: list[tuple[float, TrendSeed]] = []
    for seed in TRENDS:
        overlap = len(set(seed.tags) & tags)
        relevance = 0.35 if overlap == 0 else min(1.0, 0.45 + 0.15 * overlap)
        scored.append((seed.impact * relevance, seed))

    scored.sort(key=lambda item: item[0], reverse=True)
    signals = [
        TrendSignal(
            name=seed.name,
            category=seed.category,
            horizon=seed.horizon,
            adoption=seed.adoption,
            impact_score=seed.impact,
            relevance=round(min(1.0, len(set(seed.tags) & tags) * 0.22 + 0.3), 2),
            role_impact=seed.role_impact,
            evidence=list(seed.evidence),
        )
        for _, seed in scored[:limit]
    ]
    spec, _ = resolve_role(role)
    return TrendSignalSet(
        domain=spec.title,
        signals=signals,
        notes=[
            "Signals are curated priors with horizons, not quantitative forecasts.",
            "Higher relevance indicates stronger expected impact on this role.",
        ],
    )


__all__ = ["TRENDS", "TrendSeed", "select_trends"]
