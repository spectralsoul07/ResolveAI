# Decision log

| ID | Decision | Alternative | Reason / trade-off |
|---|---|---|---|
| D001 | Use a synthetic local FastAPI application and SQLite ledger | Use a real company API | No authorised company access; reproducible and safe demonstration. |
| D002 | Separate smoke tests and failing business contract tests | Hide intentional failures using xfail | An agent must see real failures and later prove its fix with the same contracts. |
| D003 | Use integer paise for sums | Floating-point currency | Avoid rounding errors in aggregation. |
| D004 | Explicit versioned calling-hours policy | Treat every user-reported issue as a bug | Prevent inappropriate changes to intentional behaviour. Policy is fictional, not legal advice. |
| D005 | Seed with fixed dates and stable identifiers | Use current time/random fixtures | Reproducible tests and demonstrations on any date. |
| D006 | Use simple Python modules and actual HTTP endpoints first | Start with a multi-agent framework | Establish evidence-producing tools before adding AI; additional orchestration is pending. |
