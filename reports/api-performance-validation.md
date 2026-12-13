# API Inventory and Performance

**Status:** Informational smoke evidence

- OpenAPI inventory: 39 operations; 24 bearer-protected and 15 public.
- Versioned registration, login, and system routes are public. Legacy session inspection/deletion/transcript routes now require authentication and ownership; other legacy workflow routes remain public.
- The existing API health endpoint returned `ok`.
- Five local health samples had a median latency of 158.4 ms and a maximum of 584.5 ms.

These five samples are a local smoke check, not a load test, percentile analysis, or service-level objective.
