# Agent catalogue

Fifteen agents are registered in `app/agents/catalog.py`. Thirteen are
product-facing (the twelve listed in the product brief plus the roadmap and
report stages); `hiring_manager` and `interview_evaluator` are supporting agents
required by a realistic interview loop.

Every agent declares a canonical `name`, `title`, `stage`, optional skills/tools
and an internal Pydantic output schema. Structured output is validated at the
model boundary; a failure triggers a bounded repair retry and then a domain
error. Agents never return raw model text to the API.

Routing labels (`TaskKind`) name the generation class. The hybrid router uses
them to prefer the cloud provider and to decide whether personal-data consent is
required. See [ai-provider-configuration.md](ai-provider-configuration.md).

---

## Assessment agents

### `resume_intelligence` — Resume Intelligence Agent

- **Stage:** assessment
- **Tools:** `resume_parser`, `skill_normalizer`, `ats_scorer`
- **Task kind:** `resume_extraction`
- **Output:** `ResumeAnalysis` — contact details, summary, experience, education,
  projects, normalised skills with evidence, and an explainable ATS score.
- **Behaviour:** parses PDF (PyMuPDF, pypdf fallback), DOCX and text/markdown;
  normalises skill aliases; keeps evidence references so scores are auditable.
  Always runs locally because the input is personal data.

### `ats` — ATS Analysis Agent

- **Stage:** assessment
- **Tools:** `ats_scorer`, `skill_normalizer`
- **Task kind:** `ats_deep`
- **Output:** `ATSAgentReport` — overall score, skill alignment, experience
  alignment, keyword coverage, missing qualifications, recommendations and an
  explicit `deterministic` provenance marker.
- **Behaviour:** the score is computed deterministically from the resume and job
  description. The model adds a review of alignment and gaps; it cannot change
  the numeric score.

### `project_auditor` — Project Auditor Agent

- **Stage:** assessment
- **Tools:** `github_repo`, `code_quality_scorer`
- **Task kind:** `project_audit`
- **Output:** `PortfolioEvaluation` — per-repository quality across documentation,
  testing, CI, structure, activity and maintainability, plus a portfolio score.
- **Behaviour:** GitHub metadata only (no code execution). A failing repository
  becomes a warning; the portfolio fails only when nothing can be audited.

---

## Planning agents

### `career_twin` — Career Twin Agent

- **Stage:** planning
- **Tools:** `role_requirements`, `market_outlook`
- **Task kind:** `career_twin`
- **Output:** `CareerTwin` — target role, match score, weighted skill gaps,
  readiness, trajectory points, recommendations and strengths.
- **Behaviour:** gap maths and match scoring are deterministic; the model adds
  trajectory reasoning and role-specific judgement.

### `future_trends` — Future Trends Agent

- **Stage:** planning
- **Tools:** `trend_signals`
- **Task kind:** `future_skills`
- **Output:** `FutureTrends` — grounded signals, horizon, affected skills and
  recommendations.
- **Behaviour:** signals come from the curated trend catalogue and carry a
  grounded/inferred label. The model explains implications but does not invent
  market statistics.

### `roadmap` — Roadmap Generation Agent

- **Stage:** planning
- **Tools:** none (reads persisted artefacts)
- **Task kind:** `roadmap`
- **Output:** `Roadmap` — ordered phases, objectives, skills, projects,
  resources, milestones and success metrics.
- **Behaviour:** a hard budget check enforces
  `total_hours <= horizon_weeks * hours_per_week`; the review node can send the
  draft back once before persisting.

---

## Research agent

### `company_intelligence` — Company Intelligence Agent

- **Stage:** research
- **Tools:** `company_research`, `role_requirements`
- **Task kind:** `company_research`
- **Output:** `CompanyAnalysis` — profile, culture signals, likely interview
  loop, role expectations, preparation plan and sources.
- **Behaviour:** curated catalogue first. Unknown companies are labelled as
  inferred instead of receiving fabricated facts.

---

## Interview agents

All interviewers share `InterviewerAgent` and produce an `InterviewQuestion`
with a round, difficulty, rationale and evaluation criteria. The interview graph
selects the agent by round.

| Agent | Round | Focus |
| --- | --- | --- |
| `hr_interviewer` | `hr` | Motivation, role fit, career narrative, preferences, process expectations |
| `technical_interviewer` | `technical` | Implementation reasoning, debugging, language internals, data access, testing, performance |
| `system_design_interviewer` | `system_design` | Requirements, data modelling, scalability, consistency, failure handling, observability |
| `behavioral_interviewer` | `behavioral` | STAR-style ownership, conflict, influence, failure and learning |
| `hiring_manager` | `hiring_manager` | Ownership, prioritisation, stakeholders, growth, 30/60/90 fit |
| `adversarial` | `adversarial` | Fair, specific probes that test unsupported claims and shallow reasoning |

Modes:

- `quick` — the chosen `interview_type`, short loop.
- `full_loop` — HR → technical → system design → behavioural → hiring manager.
- `custom` — only the rounds listed in `rounds`.

When an answer scores below 70 and `adversarial_enabled` is true, the graph can
insert one adversarial probe before continuing.

### `interview_evaluator` — Interview Evaluator Agent

- **Stage:** interview
- **Task kind:** `interview_evaluation` (system-design and adversarial rounds use
  their own task kinds)
- **Output:** `AnswerEvaluation` — six-dimension scores, strengths, gaps,
  coaching, red flags and an overall score.
- **Behaviour:** grades the answer against the question that was asked. The
  final `Scorecard` aggregates answered questions and produces a hire
  recommendation.

---

## Synthesis agent

### `report` — Report Agent

- **Stage:** synthesis
- **Tools:** none (reads persisted artefacts)
- **Task kind:** `report`
- **Output:** `FinalReport` — executive summary, readiness score, strengths,
  gaps, prioritised actions and per-stage sections.
- **Behaviour:** read-only aggregation. Stages that were not run are emitted as
  `status="missing"` with a reason. The report never fabricates a stage result.

---

## Deterministic tools

| Tool | Purpose |
| --- | --- |
| `resume_parser` | PDF/DOCX/text extraction with size and type validation |
| `skill_normalizer` | Canonical skill aliases, categories and levels |
| `ats_scorer` | Explainable keyword/experience scoring |
| `role_requirements` | Curated role expectations |
| `market_outlook` | Heuristic demand, hiring bar and compensation context |
| `company_research` | Curated company profiles and interview patterns |
| `trend_signals` | Curated technology trends and affected skills |
| `code_quality_scorer` | Six-dimension repository scoring |
| `github_repo` | GitHub metadata via REST (mockable in tests) |
| `memory_recall` | Episodic recall for agent context |

Tools are declarative: each declares an input model, tags and a `should_run`
policy. `ToolRouter` executes them with a timeout and bounded concurrency and
returns a bundle of results plus warnings.

---

## Memory attribution

Every agent writes episodic notes through `AgentDeps.memory` with its canonical
name, a `MemoryKind` and an importance score. Those notes are mirrored into the
relational `user_memory` table and are visible through `GET /api/v1/memory`.
