# Model Provider Validation

**Status:** PASS with one recorded runtime failure

- Application-level fallback from a deliberately unavailable primary provider to `gemma4:e4b` succeeded in 16.7 seconds.
- `nomic-embed-text:latest` returned a finite 768-dimensional embedding.
- Direct Qwen and Gemma checks succeeded.
- One direct `llama3.1:8b` invocation crashed on Windows with error `0xc0000409`; it was not retried.

The crash is recorded as a model/runtime compatibility risk, not treated as an application fallback failure. This was a local-provider smoke check, not a throughput or quality benchmark.
