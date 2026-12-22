"""Canonical skill taxonomy.

A curated catalogue is used for three things:

* normalising free-text skills from resumes ("js" -> "JavaScript"),
* grounding ATS keyword coverage,
* computing deterministic skill gaps against role requirements.

It is intentionally data-driven so it can be replaced by a database table or
an O*NET import without changing any agent.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from app.models.resume import SkillCategory, SkillLevel

L, F, D, DB, CL, DO, ML, T, AR, S, DM = (
    SkillCategory.LANGUAGE,
    SkillCategory.FRAMEWORK,
    SkillCategory.DATA,
    SkillCategory.DATABASE,
    SkillCategory.CLOUD,
    SkillCategory.DEVOPS,
    SkillCategory.ML,
    SkillCategory.TOOLING,
    SkillCategory.ARCHITECTURE,
    SkillCategory.SOFT,
    SkillCategory.DOMAIN,
)


@dataclass(frozen=True, slots=True)
class SkillDefinition:
    name: str
    category: SkillCategory
    aliases: tuple[str, ...]
    demand: float
    related: tuple[str, ...] = ()


# fmt: off
SKILLS: tuple[SkillDefinition, ...] = (
    # Languages
    SkillDefinition("Python", L, ("python", "python3"), 10, ("FastAPI", "Pandas")),
    SkillDefinition("JavaScript", L, ("javascript", "js", "es6"), 9, ("TypeScript", "React")),
    SkillDefinition("TypeScript", L, ("typescript", "ts"), 9, ("JavaScript", "React")),
    SkillDefinition("Java", L, ("java", "java 17", "java17"), 8, ("Spring Boot", "Kafka")),
    SkillDefinition("Go", L, ("golang", "go lang"), 8, ("Kubernetes", "Microservices")),
    SkillDefinition("C++", L, ("c++", "cpp", "c plus plus"), 7, ("Rust", "CUDA")),
    SkillDefinition("C#", L, ("c#", "csharp", ".net c#"), 7, (".NET", "Azure")),
    SkillDefinition("Rust", L, ("rust",), 7, ("C++", "WebAssembly")),
    SkillDefinition("SQL", L, ("sql", "t-sql", "pl/sql"), 10, ("PostgreSQL", "Data Modeling")),
    SkillDefinition("R", L, ("r programming", "rstats"), 5, ("Statistics", "Pandas")),
    SkillDefinition("Scala", L, ("scala",), 5, ("Apache Spark", "Kafka")),
    SkillDefinition("Kotlin", L, ("kotlin",), 6, ("Android", "Java")),
    SkillDefinition("Swift", L, ("swift", "swiftui"), 5, ("iOS", "Mobile Development")),
    SkillDefinition("Bash", L, ("bash", "shell scripting", "shell script"), 6, ("Linux", "CI/CD")),
    SkillDefinition("Ruby", L, ("ruby", "ruby on rails", "rails"), 4, ("Python", "PostgreSQL")),
    # Frontend
    SkillDefinition("React", F, ("react", "reactjs", "react.js"), 9, ("Next.js", "TypeScript")),
    SkillDefinition("Next.js", F, ("nextjs", "next.js"), 8, ("React", "Server-Side Rendering")),
    SkillDefinition("Vue.js", F, ("vue", "vuejs", "vue.js"), 6, ("JavaScript",)),
    SkillDefinition("Angular", F, ("angular",), 5, ("TypeScript",)),
    SkillDefinition("Svelte", F, ("svelte", "sveltekit"), 5, ("JavaScript",)),
    SkillDefinition("Tailwind CSS", F, ("tailwind", "tailwindcss"), 7, ("HTML/CSS", "React")),
    SkillDefinition("HTML/CSS", F, ("html", "css", "html5", "css3"), 8, ("Accessibility",)),
    SkillDefinition("Redux", F, ("redux", "zustand", "state management"), 6, ("React",)),
    SkillDefinition("React Native", F, ("react native", "expo"), 6, ("React", "Mobile Development")),
    SkillDefinition("Flutter", F, ("flutter", "dart"), 5, ("Mobile Development",)),
    SkillDefinition("Mobile Development", F, ("mobile app", "mobile application", "android", "ios", "app store"), 6, ("Kotlin", "Swift")),
    SkillDefinition("Accessibility", F, ("wcag", "a11y", "accessibility"), 5, ("HTML/CSS",)),
    # Backend / APIs
    SkillDefinition("FastAPI", F, ("fastapi",), 8, ("Python", "REST APIs")),
    SkillDefinition("Django", F, ("django", "django rest framework", "drf"), 7, ("Python",)),
    SkillDefinition("Flask", F, ("flask",), 5, ("Python",)),
    SkillDefinition("Node.js", F, ("node", "nodejs", "node.js"), 8, ("Express.js", "TypeScript")),
    SkillDefinition("Express.js", F, ("express", "expressjs", "express.js"), 6, ("Node.js",)),
    SkillDefinition("Spring Boot", F, ("spring boot", "springboot", "spring"), 7, ("Java",)),
    SkillDefinition(".NET", F, (".net", "dotnet", "asp.net", "asp.net core"), 6, ("C#", "Azure")),
    SkillDefinition("GraphQL", F, ("graphql", "apollo"), 6, ("REST APIs", "API Design")),
    SkillDefinition("REST APIs", F, ("rest api", "restful", "rest", "openapi", "swagger"), 9, ("API Design",)),
    SkillDefinition("gRPC", F, ("grpc", "protobuf", "protocol buffers"), 6, ("Microservices",)),
    SkillDefinition("Microservices", AR, ("microservice", "microservices"), 8, ("Distributed Systems", "Docker")),
    SkillDefinition("Celery", F, ("celery", "background jobs"), 5, ("Python", "Redis")),
    SkillDefinition("Kafka", F, ("kafka", "event streaming"), 8, ("Event-Driven Architecture", "Java")),
    SkillDefinition("RabbitMQ", F, ("rabbitmq", "amqp"), 5, ("Kafka",)),
    SkillDefinition("WebSockets", F, ("websocket", "websockets", "socket.io"), 5, ("REST APIs",)),
    # Data engineering & analytics
    SkillDefinition("Pandas", D, ("pandas",), 8, ("Python", "NumPy")),
    SkillDefinition("NumPy", D, ("numpy",), 7, ("Pandas", "Python")),
    SkillDefinition("Statistics", D, ("statistics", "statistical analysis", "hypothesis testing"), 7, ("Machine Learning", "R")),
    SkillDefinition("Apache Spark", D, ("spark", "pyspark", "apache spark"), 8, ("Scala", "ETL")),
    SkillDefinition("Airflow", D, ("airflow", "apache airflow", "dag"), 8, ("ETL", "Python")),
    SkillDefinition("dbt", D, ("dbt", "data build tool"), 7, ("Data Modeling", "SQL")),
    SkillDefinition("Snowflake", D, ("snowflake", "snowpark"), 7, ("Data Warehousing", "SQL")),
    SkillDefinition("BigQuery", D, ("bigquery", "big query"), 7, ("Data Warehousing", "GCP")),
    SkillDefinition("Databricks", D, ("databricks",), 7, ("Apache Spark", "Delta Lake")),
    SkillDefinition("Delta Lake", D, ("delta lake", "iceberg", "apache iceberg", "hudi"), 6, ("Databricks", "Data Warehousing")),
    SkillDefinition("ETL", D, ("etl", "elt", "data pipeline", "data pipelines"), 9, ("Airflow", "SQL")),
    SkillDefinition("Data Modeling", D, ("data modeling", "dimensional modeling", "star schema", "data model"), 8, ("SQL", "Data Warehousing")),
    SkillDefinition("Data Warehousing", D, ("data warehouse", "data warehousing", "lakehouse"), 8, ("Data Modeling", "Snowflake")),
    SkillDefinition("Tableau", D, ("tableau",), 5, ("Data Visualization",)),
    SkillDefinition("Power BI", D, ("power bi", "powerbi"), 5, ("Data Visualization",)),
    SkillDefinition("Data Visualization", D, ("data visualization", "dashboards", "looker"), 6, ("Tableau", "Power BI")),
    SkillDefinition("A/B Testing", D, ("a/b test", "a/b testing", "experimentation", "ab test"), 6, ("Statistics", "Product Analytics")),
    SkillDefinition("Product Analytics", D, ("product analytics", "amplitude", "mixpanel"), 5, ("A/B Testing",)),
    # Databases / storage
    SkillDefinition("PostgreSQL", DB, ("postgres", "postgresql", "psql"), 9, ("SQL", "Database Indexing")),
    SkillDefinition("MySQL", DB, ("mysql", "mariadb"), 6, ("SQL",)),
    SkillDefinition("MongoDB", DB, ("mongodb", "mongo"), 6, ("NoSQL",)),
    SkillDefinition("Redis", DB, ("redis", "memcached"), 8, ("Caching",)),
    SkillDefinition("Elasticsearch", DB, ("elasticsearch", "opensearch", "elk"), 6, ("Observability",)),
    SkillDefinition("DynamoDB", DB, ("dynamodb",), 5, ("AWS", "NoSQL")),
    SkillDefinition("NoSQL", DB, ("nosql",), 6, ("MongoDB", "DynamoDB")),
    SkillDefinition("Cassandra", DB, ("cassandra", "scylladb"), 4, ("Distributed Systems",)),
    SkillDefinition("Database Indexing", DB, ("indexing", "query optimization", "query tuning"), 7, ("PostgreSQL", "SQL")),
    SkillDefinition("pgvector", DB, ("pgvector", "vector database", "vector databases", "pinecone", "weaviate", "qdrant", "milvus"), 7, ("RAG", "Embeddings")),
    SkillDefinition("Neo4j", DB, ("neo4j", "graph database", "cypher"), 4, ("Knowledge Graphs",)),
    SkillDefinition("Caching", AR, ("caching", "cache", "cdn"), 7, ("Redis", "Scalability")),
    # Machine learning / AI
    SkillDefinition("Machine Learning", ML, ("machine learning", "ml models", "ml model", "supervised learning"), 10, ("Deep Learning", "scikit-learn")),
    SkillDefinition("Deep Learning", ML, ("deep learning", "neural network", "neural networks"), 9, ("PyTorch", "Transformers")),
    SkillDefinition("PyTorch", ML, ("pytorch", "torch"), 9, ("Deep Learning", "Transformers")),
    SkillDefinition("TensorFlow", ML, ("tensorflow", "keras"), 6, ("Deep Learning",)),
    SkillDefinition("scikit-learn", ML, ("scikit-learn", "sklearn", "scikit learn"), 7, ("Machine Learning", "Feature Engineering")),
    SkillDefinition("NLP", ML, ("nlp", "natural language processing", "text classification"), 8, ("Transformers", "LLMs")),
    SkillDefinition("Computer Vision", ML, ("computer vision", "opencv", "image classification"), 7, ("Deep Learning", "PyTorch")),
    SkillDefinition("LLMs", ML, ("llm", "llms", "large language model", "large language models"), 10, ("Prompt Engineering", "RAG")),
    SkillDefinition("RAG", ML, ("rag", "retrieval augmented generation", "retrieval-augmented"), 9, ("LLMs", "pgvector")),
    SkillDefinition("LangChain", ML, ("langchain",), 7, ("LLMs", "Agentic AI")),
    SkillDefinition("LangGraph", ML, ("langgraph",), 7, ("Agentic AI", "LangChain")),
    SkillDefinition("Agentic AI", ML, ("agentic ai", "multi-agent", "multi agent", "agent orchestration", "ai agents"), 9, ("LLMs", "LangGraph")),
    SkillDefinition("Prompt Engineering", ML, ("prompt engineering", "prompt design", "few-shot"), 8, ("LLMs",)),
    SkillDefinition("Fine-tuning", ML, ("fine-tuning", "fine tuning", "finetuning", "lora", "peft", "rlhf"), 8, ("LLMs", "Transformers")),
    SkillDefinition("MLOps", ML, ("mlops", "model deployment", "model serving", "model monitoring", "model registry"), 9, ("Docker", "CI/CD")),
    SkillDefinition("Model Evaluation", ML, ("model evaluation", "evaluation harness", "llm evals", "evals", "golden dataset", "benchmarking"), 8, ("Machine Learning", "RAG")),
    SkillDefinition("Feature Engineering", ML, ("feature engineering", "feature store", "feature pipeline"), 7, ("Machine Learning", "Pandas")),
    SkillDefinition("Transformers", ML, ("transformers", "attention mechanism", "hugging face", "huggingface"), 8, ("Deep Learning", "LLMs")),
    SkillDefinition("vLLM", ML, ("vllm", "tgi", "inference optimization", "quantization", "gguf"), 7, ("LLMs", "MLOps")),
    SkillDefinition("Embeddings", ML, ("embeddings", "embedding model", "sentence transformers", "sentence-transformers"), 8, ("RAG", "pgvector")),
    SkillDefinition("Recommender Systems", ML, ("recommender system", "recommendation engine", "ranking model"), 6, ("Machine Learning", "Feature Engineering")),
    SkillDefinition("Time Series", ML, ("time series", "forecasting", "arima", "prophet"), 6, ("Statistics", "Machine Learning")),
    SkillDefinition("Generative AI", ML, ("generative ai", "genai", "diffusion models", "stable diffusion"), 9, ("LLMs", "Fine-tuning")),
    SkillDefinition("AI Governance", ML, ("ai governance", "ai safety", "responsible ai", "eu ai act", "model risk"), 7, ("Model Evaluation", "Security")),
    # Cloud / DevOps
    SkillDefinition("AWS", CL, ("aws", "amazon web services", "ec2", "s3", "lambda", "eks", "ecs"), 10, ("Terraform", "Cloud Architecture")),
    SkillDefinition("Azure", CL, ("azure", "microsoft azure", "aks"), 8, ("Terraform", ".NET")),
    SkillDefinition("GCP", CL, ("gcp", "google cloud", "gke", "cloud run"), 7, ("BigQuery", "Kubernetes")),
    SkillDefinition("Docker", DO, ("docker", "containerization", "containers", "containerized"), 9, ("Kubernetes", "Microservices")),
    SkillDefinition("Kubernetes", DO, ("kubernetes", "k8s", "helm", "eks", "gke"), 9, ("Docker", "Cloud Architecture")),
    SkillDefinition("Terraform", DO, ("terraform", "infrastructure as code", "iac", "pulumi"), 8, ("AWS", "CI/CD")),
    SkillDefinition("CI/CD", DO, ("ci/cd", "continuous integration", "continuous delivery", "github actions", "jenkins", "gitlab ci", "argocd"), 9, ("Docker", "DevOps")),
    SkillDefinition("DevOps", DO, ("devops", "platform engineering", "sre"), 8, ("CI/CD", "Observability")),
    SkillDefinition("Linux", DO, ("linux", "ubuntu", "unix"), 8, ("Bash", "Networking")),
    SkillDefinition("Serverless", CL, ("serverless", "aws lambda", "cloud functions"), 6, ("AWS", "Microservices")),
    SkillDefinition("Cloud Architecture", AR, ("cloud architecture", "solution architecture", "well-architected"), 8, ("AWS", "System Design")),
    SkillDefinition("Observability", DO, ("observability", "prometheus", "grafana", "opentelemetry", "otel", "datadog"), 8, ("DevOps", "Incident Response")),
    SkillDefinition("Incident Response", DO, ("incident response", "on-call", "postmortem", "post-mortem"), 6, ("Observability", "Site Reliability Engineering")),
    SkillDefinition("Site Reliability Engineering", DO, ("sre", "reliability engineering", "slo", "sla"), 7, ("Observability", "Incident Response")),
    SkillDefinition("FinOps", DO, ("finops", "cloud cost", "cost optimization"), 5, ("AWS", "Cloud Architecture")),
    SkillDefinition("Networking", DO, ("networking", "tcp/ip", "dns", "load balancer", "load balancing"), 6, ("Linux", "Cloud Architecture")),
    # Architecture / security
    SkillDefinition("System Design", AR, ("system design", "distributed system design", "architecture design"), 9, ("Distributed Systems", "Scalability")),
    SkillDefinition("Distributed Systems", AR, ("distributed systems", "consensus", "raft", "eventual consistency"), 8, ("System Design", "Kafka")),
    SkillDefinition("Event-Driven Architecture", AR, ("event-driven", "event driven", "pub/sub", "cqrs"), 7, ("Kafka", "Microservices")),
    SkillDefinition("API Design", AR, ("api design", "api contract", "idempotency", "rate limiting"), 7, ("REST APIs", "GraphQL")),
    SkillDefinition("Domain-Driven Design", AR, ("domain-driven design", "ddd", "bounded context"), 5, ("Microservices", "System Design")),
    SkillDefinition("Scalability", AR, ("scalability", "high availability", "horizontal scaling", "throughput"), 7, ("System Design", "Caching")),
    SkillDefinition("Security", AR, ("security", "appsec", "application security", "threat modeling"), 8, ("OAuth", "OWASP")),
    SkillDefinition("OAuth", AR, ("oauth", "oauth2", "oidc", "jwt", "saml", "sso"), 7, ("Security", "API Design")),
    SkillDefinition("OWASP", AR, ("owasp", "secure coding", "vulnerability management", "penetration testing"), 6, ("Security",)),
    SkillDefinition("Testing", T, ("unit testing", "pytest", "jest", "test automation", "integration testing", "tdd"), 9, ("CI/CD", "Code Review")),
    SkillDefinition("Code Review", T, ("code review", "pull request review", "pair programming"), 7, ("Testing", "Collaboration")),
    SkillDefinition("Git", T, ("git", "github", "gitlab", "version control"), 9, ("CI/CD", "Code Review")),
    # Product / soft
    SkillDefinition("Leadership", S, ("leadership", "led a team", "team lead", "people management", "mentoring", "mentored"), 8, ("Stakeholder Management", "Communication")),
    SkillDefinition("Stakeholder Management", S, ("stakeholder management", "stakeholders", "cross-functional", "cross functional"), 7, ("Communication", "Leadership")),
    SkillDefinition("Communication", S, ("communication", "presentation", "presented to", "written communication"), 8, ("Stakeholder Management", "Technical Writing")),
    SkillDefinition("Problem Solving", S, ("problem solving", "root cause", "debugging", "troubleshooting"), 8, ("System Design",)),
    SkillDefinition("Ownership", S, ("ownership", "end-to-end ownership", "took ownership", "drove the"), 8, ("Leadership", "Problem Solving")),
    SkillDefinition("Collaboration", S, ("collaboration", "collaborated", "partnered with", "teamwork"), 7, ("Communication", "Code Review")),
    SkillDefinition("Product Thinking", S, ("product thinking", "product sense", "customer discovery", "user research"), 6, ("Stakeholder Management",)),
    SkillDefinition("Agile/Scrum", S, ("agile", "scrum", "kanban", "sprint", "sprints"), 6, ("Collaboration", "Product Thinking")),
    SkillDefinition("Technical Writing", S, ("technical writing", "design doc", "design docs", "documentation", "rfc"), 7, ("Communication",)),
    SkillDefinition("Mentoring", S, ("mentoring", "coaching", "onboarded", "onboarding"), 6, ("Leadership", "Communication")),
    SkillDefinition("Hiring", S, ("technical hiring", "interviewing", "recruiting", "hiring manager"), 6, ("Leadership", "Communication")),
    SkillDefinition("Performance Optimization", T, ("web performance", "core web vitals", "latency optimization", "profiling", "performance tuning"), 7, ("Scalability", "Testing")),
    # Domains
    SkillDefinition("Fintech", DM, ("fintech", "payments", "banking", "trading systems"), 6, ("Security", "Data Modeling")),
    SkillDefinition("Healthcare", DM, ("healthcare", "healthtech", "clinical", "hipaa"), 5, ("Security", "Data Modeling")),
    SkillDefinition("E-commerce", DM, ("e-commerce", "ecommerce", "marketplace", "retail"), 6, ("Scalability", "Recommender Systems")),
    SkillDefinition("SaaS", DM, ("saas", "b2b saas", "multi-tenant", "multitenant"), 6, ("System Design", "Product Thinking")),
    SkillDefinition("Supply Chain", DM, ("supply chain", "logistics", "warehouse management"), 4, ("Data Modeling", "Optimization")),
    SkillDefinition("Optimization", DM, ("optimization", "linear programming", "operations research", "or-tools"), 5, ("Statistics", "Machine Learning")),
)
# fmt: on

_BY_NAME: dict[str, SkillDefinition] = {skill.name: skill for skill in SKILLS}
_ALIAS_TO_NAME: dict[str, str] = {}
for _skill in SKILLS:
    _ALIAS_TO_NAME[_skill.name.lower()] = _skill.name
    for _alias in _skill.aliases:
        _ALIAS_TO_NAME.setdefault(_alias.lower(), _skill.name)


def _alias_pattern(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias)
    # Short alphabetic aliases ("Go", "R") must be case-sensitive to avoid noise.
    flags = re.IGNORECASE if len(alias) > 2 or not alias.isalpha() else 0
    return re.compile(rf"(?<![\w]){escaped}(?![\w])", flags)


_PATTERNS: tuple[tuple[SkillDefinition, re.Pattern[str]], ...] = tuple(
    (skill, _alias_pattern(alias)) for skill in SKILLS for alias in {skill.name, *skill.aliases}
)

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?;])\s+|\n+")


def normalize_skill(name: str) -> str | None:
    """Return the canonical skill name for an alias, or ``None``."""
    return _ALIAS_TO_NAME.get(name.strip().lower())


def skill_definition(name: str) -> SkillDefinition | None:
    canonical = normalize_skill(name)
    return _BY_NAME.get(canonical) if canonical else None


def demand_for(name: str) -> float:
    definition = skill_definition(name)
    return definition.demand if definition else 5.0


def related_skills(name: str) -> tuple[str, ...]:
    definition = skill_definition(name)
    return definition.related if definition else ()


def all_skill_names() -> list[str]:
    return [skill.name for skill in SKILLS]


def detect_skills(text: str, *, max_skills: int = 60) -> list[dict[str, Any]]:
    """Detect skills with mention counts and a supporting sentence."""
    if not text:
        return []

    lowered = text.lower()
    sentences: list[str] | None = None
    found: dict[str, dict[str, Any]] = {}

    for skill, pattern in _PATTERNS:
        matches = pattern.findall(lowered if pattern.flags & re.IGNORECASE else text)
        if not matches:
            continue
        existing = found.get(skill.name)
        if existing:
            existing["mentions"] = int(existing["mentions"]) + len(matches)
            continue

        if sentences is None:
            sentences = [s.strip() for s in _SENTENCE_SPLIT.split(text) if s.strip()]
        evidence = next((s for s in sentences if pattern.search(s)), "")
        found[skill.name] = {
            "name": skill.name,
            "category": skill.category,
            "mentions": len(matches),
            "demand": skill.demand,
            "evidence": evidence[:240],
        }

    ranked = sorted(
        found.values(),
        key=lambda item: (int(item["mentions"]), float(item["demand"])),
        reverse=True,
    )
    return ranked[:max_skills]


def level_from_years(years: float | None, *, mentions: int = 1) -> SkillLevel:
    """Translate experience duration into a proficiency band."""
    if years is None:
        if mentions >= 4:
            return SkillLevel.ADVANCED
        if mentions >= 2:
            return SkillLevel.INTERMEDIATE
        return SkillLevel.INTERMEDIATE
    if years >= 8:
        return SkillLevel.EXPERT
    if years >= 4:
        return SkillLevel.ADVANCED
    if years >= 1.5:
        return SkillLevel.INTERMEDIATE
    return SkillLevel.BEGINNER


LEVEL_WEIGHT: dict[SkillLevel, int] = {
    SkillLevel.BEGINNER: 0,
    SkillLevel.INTERMEDIATE: 1,
    SkillLevel.ADVANCED: 2,
    SkillLevel.EXPERT: 3,
}


@lru_cache(maxsize=256)
def level_weight(level: SkillLevel) -> int:
    return LEVEL_WEIGHT[level]


__all__ = [
    "LEVEL_WEIGHT",
    "SKILLS",
    "SkillDefinition",
    "all_skill_names",
    "demand_for",
    "detect_skills",
    "level_from_years",
    "level_weight",
    "normalize_skill",
    "related_skills",
    "skill_definition",
]
