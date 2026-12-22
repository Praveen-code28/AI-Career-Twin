# AI provider configuration

CareerTwin AI supports two inference providers behind one interface:

- **Local** — Ollama, using its HTTP API with JSON-Schema constrained output.
- **Cloud** — Adaption, enabled only when an API key is configured.

`LLMRouter` selects a provider per generation task, applies consent and
redaction, validates structured output and performs bounded fallback.

---

## Configuration

All settings use the `CARREERTWIN_*` prefix and can come from `.env` or the
environment.

### Local (Ollama)

| Variable | Default | Purpose |
| --- | --- | --- |
| `CARREERTWIN_OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama endpoint |
| `CARREERTWIN_OLLAMA_MODEL` | `qwen3.5:9b` | Preferred model |
| `CARREERTWIN_OLLAMA_FALLBACK_MODELS` | `llama3.1:8b,gemma4:e4b,qwen3.5:9b` | Fallback models (comma-separated) |
| `CARREERTWIN_OLLAMA_TIMEOUT_SECONDS` | `240` | Per-request timeout |
| `CARREERTWIN_OLLAMA_NUM_CTX` | `16384` | Context window |
| `CARREERTWIN_OLLAMA_NUM_PREDICT` | `4096` | Max generated tokens |
| `CARREERTWIN_OLLAMA_KEEP_ALIVE` | `30m` | How long Ollama keeps the model loaded |
| `CARREERTWIN_OLLAMA_MAX_CONCURRENCY` | `4` | Bounded concurrent calls |
| `CARREERTWIN_LLM_TEMPERATURE` | `0.2` | Default sampling temperature |
| `CARREERTWIN_LLM_MAX_RETRIES` | `2` | Repair attempts for invalid output |

The app never pulls a model. If the preferred model is missing, it tries each
fallback model in order. If none are available, health is `degraded` and
generation raises `ModelUnavailableError`.

### Cloud (Adaption)

| Variable | Default | Purpose |
| --- | --- | --- |
| `CARREERTWIN_ADAPTION_API_KEY` | unset | Enables the cloud provider when present |
| `CARREERTWIN_ADAPTION_MODEL` | `qwen3.5-397b` | Cloud model |
| `CARREERTWIN_ADAPTION_ENABLED` | unset | Explicit on/off override |
| `CARREERTWIN_ADAPTION_BASE_URL` | unset | Override the SDK default endpoint |
| `CARREERTWIN_ADAPTION_TIMEOUT_SECONDS` | `120` | Per-request timeout |
| `CARREERTWIN_ADAPTION_MAX_RETRIES` | `2` | Retries before fallback |
| `CARREERTWIN_ADAPTION_MAX_CONCURRENCY` | `4` | Bounded concurrent calls |

`adaption_configured` is true when either:

- `CARREERTWIN_ADAPTION_ENABLED=true`, or
- `CARREERTWIN_ADAPTION_ENABLED` is unset **and** an API key is present.

Set `CARREERTWIN_ADAPTION_ENABLED=false` to keep a key configured but disabled.

### Routing and privacy

| Variable | Default | Purpose |
| --- | --- | --- |
| `CARREERTWIN_CLOUD_CONSENT_DEFAULT` | `false` | Default when a request omits `allow_cloud` |
| `CARREERTWIN_CLOUD_REDACTION_ENABLED` | `true` | Redact identifiers before cloud calls |
| `CARREERTWIN_ROUTING_CLOUD_TASKS` | see below | Comma-separated task kinds that prefer the cloud |

Default cloud-preferred tasks:

```
ats_deep,future_skills,company_research,interview_evaluation,
system_design_evaluation,adversarial_evaluation,roadmap,report
```

`career_twin` and `project_audit` are also cloud-preferred by built-in policy in
`app/providers/base.py`, but are subject to consent because they carry personal
data.

---

## Provider selection

For each generation the router resolves a `TaskKind` and applies:

```
if cloud is not configured:            → local
if task is not cloud-preferred:        → local
if task carries personal data:
    require consent
if consent (or task is not personal):  → cloud
else:                                  → local
```

### Consent matrix

| Task kind | Personal data | Cloud-preferred | Without consent | With consent |
| --- | --- | --- | --- | --- |
| `resume_extraction` | yes | no | local | local |
| `ats_basic` | yes | no | local | local |
| `ats_deep` | yes | yes | local | cloud |
| `career_twin` | yes | yes | local | cloud |
| `future_skills` | no | yes | cloud | cloud |
| `company_research` | no | yes | cloud | cloud |
| `project_audit` | no | yes | cloud | cloud |
| `interview_question` | no | no | local | local |
| `interview_evaluation` | yes | yes | local | cloud |
| `system_design_evaluation` | yes | yes | local | cloud |
| `adversarial_evaluation` | yes | yes | local | cloud |
| `roadmap` | yes | yes | local | cloud |
| `report` | yes | yes | local | cloud |
| `generic` | no | no | local | local |

Consent is a per-request `contextvars.ContextVar`, set from `allow_cloud` or the
server default. Concurrent requests cannot observe each other's consent.

### Fallback rules

- **Cloud → local** on any provider error. This is always allowed and is the
  graceful path when the cloud is unavailable.
- **Local → cloud** only when the task does **not** carry personal data, or when
  consent was explicitly granted. A local failure on a personal-data task with
  no consent raises instead of silently uploading data.
- Fallback never masks the original error when both providers fail.

---

## Redaction

Before a call is dispatched to the configured cloud instance, the router applies:

- email addresses → `[email redacted]`
- LinkedIn profile URLs → `[profile link redacted]`
- phone numbers with 8+ digits → `[phone redacted]`
- short numeric tokens (years, scores) are left untouched

Redaction is defence in depth, not anonymity. Free-text names and addresses are
not reliably detectable without an NER model, so the consent gate is the primary
control. Redaction targets the configured cloud instance by identity, not by
provider name, so renaming a provider cannot bypass it.

---

## Structured output

1. The caller supplies a Pydantic schema.
2. The client sends a JSON Schema (`format`) to Ollama, or a schema instruction
   to Adaption.
3. The response is parsed and validated.
4. On failure, a bounded repair retry includes the validation error.
5. On exhaustion, `LLMOutputError` is raised; the API returns a `500` with a
   stable error code.

Raw model text is never returned to a client. Every domain response is a
validated model.

---

## Health and observability

`GET /api/v1/health` combines:

- database reachability;
- local provider availability and models;
- cloud provider availability (or `null` when disabled).

`GET /api/v1/providers` reports configuration without secrets:

```json
{
  "routing": "hybrid",
  "cloud_preferred_tasks": ["ats_deep", "..."],
  "consent_default": false,
  "redaction_enabled": true,
  "ollama_model": "qwen3.5:9b",
  "ollama_fallback_models": ["llama3.1:8b", "gemma4:e4b", "qwen3.5:9b"],
  "adaption_model": "qwen3.5-397b",
  "adaption_configured": false
}
```

`GET /api/v1/ready` is the traffic-readiness view: database reachable and a
local model available. It returns `200` with `ready: false` rather than failing,
so orchestrators can distinguish "starting" from "crashed".

---

## Operational guidance

- Keep `CLOUD_CONSENT_DEFAULT=false` and require explicit opt-in for any request
  that contains resumes, profiles, interview answers or reports.
- Keep `CLOUD_REDACTION_ENABLED=true` unless a downstream contract explicitly
  requires contact details.
- Pin the Ollama model in the deployment and pull it ahead of traffic; the app
  will not download it.
- Treat the Adaption API key as a secret: inject it from the environment or a
  secret store, never commit it, and never log it. `/providers` never returns it.
- Bound provider concurrency to what the host can serve. The router enforces the
  configured limits; Ollama will otherwise queue or fail.
- Capacity planning: a 7B model needs roughly 8–16 GB of RAM/VRAM for a 16k
  context. Raise `NUM_CTX` only if the host can hold it.

---

## Verification status

| Path | Status in this workspace |
| --- | --- |
| Local Ollama chat | Verified live with an unavailable configured primary and `gemma4:e4b` fallback; a short completion returned successfully |
| Ollama embeddings | `nomic-embed-text:latest` returned a finite 768-dimensional vector through `/api/embed`; the application does not currently call the embedding API |
| Cloud Adaption code path | Implemented and unit-tested with fake providers; **not** verified against the live service (no API key was used) |
| Consent gating | Unit-tested, including the "fallback must not bypass consent" case |
| Redaction | Unit-tested for email, phone and LinkedIn patterns |
| Structured output repair | Unit-tested for recovery and exhaustion |

During the release check, direct Qwen 3.5 and Gemma 4 requests completed, while
one direct `llama3.1:8b` request terminated in the local Ollama server with
Windows error `0xc0000409`. It was not retried. See the Ollama validation report
for durations and the resulting model-specific limitation.

See the root [README](../README.md#verified-status) for the current verified
test and container results.
