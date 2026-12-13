# Decision log

| ID | Decision | Alternative | Reason / trade-off |
|---|---|---|---|
| D001 | Use a synthetic local FastAPI application and SQLite ledger | Use a real company API | No authorised company access; reproducible and safe demonstration. |
| D002 | Separate smoke tests and failing business contract tests | Hide intentional failures using xfail | An agent must see real failures and later prove its fix with the same contracts. |
| D003 | Use integer paise for sums | Floating-point currency | Avoid rounding errors in aggregation. |
| D004 | Explicit versioned calling-hours policy | Treat every user-reported issue as a bug | Prevent inappropriate changes to intentional behaviour. Policy is fictional, not legal advice. |
| D005 | Seed with fixed dates and stable identifiers | Use current time/random fixtures | Reproducible tests and demonstrations on any date. |
| D006 | Use simple Python modules and actual HTTP endpoints first | Start with a multi-agent framework | Establish evidence-producing tools before adding AI; additional orchestration is pending. |

- Custom JSON action loop over multi-agent frameworks: easier to inspect, test, and explain within deadline. Rejected uncontrolled shell and unrestricted LLM-generated code. Trade-off: narrower supported fixes.
- Direct sandbox functions for agent tool calls: real DB and business logic without requiring a second process. FastAPI endpoints remain independently demonstrable.
- Per-case copies plus predicate allowlist: keeps original bug reproducible and avoids arbitrary execution. Engineer approves before running tests; failed attempts are removed and capped at two.
- SQLite state and events: simple local persistence, no external database. Trade-off: single-process demo, limited concurrent editing safety.
- Local review bundle rather than automatic remote PR: no repository credentials available; explicit limitation. No production mutation.
- Scripted integration tests separate from real Gemini evaluation: deterministic workflow coverage must not be presented as model accuracy. Live evaluation records pass/fail, time and tokens.
