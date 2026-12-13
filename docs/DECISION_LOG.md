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


## Reliability decisions from live testing

| ID | Implemented decision | Alternative rejected / trade-off |
|---|---|---|
| D007 | Retry transient provider 5xx with bounded exponential backoff and jitter | Immediate failure loses momentum; unbounded retries waste quota and time. Quota errors remain terminal for a turn. |
| D008 | Use stable case IDs and ordering in Streamlit | Identical title labels and reordering made selection ambiguous after reruns. |
| D009 | Execute approved regression and review preparation locally | Asking Gemini to select a known next action adds unnecessary dependency and cost. Human approval remains mandatory. |
| D010 | Evaluate failed patch recovery with controlled injection and bounded recovery turns | A naturally correct model patch does not reliably exercise failure handling. Explicitly disclose injected fault and simulated approvals. |
| D011 | Preserve failed and successful evaluation runs separately | Reporting only successful attempts would hide model reliability issues. The consolidated result remains 1/5. |
| D012 | Defer additional model-provider changes and output repair until tested | Quota exhaustion prevents meaningful live verification; prioritise the working, documented MVP instead of unvalidated changes. |
