# Known limitations — Phase 1

- This is a working sample application, not the finished AI platform. No LLM, UI, agent memory, authentication, RBAC, approval flow, PR integration or automatic recovery yet.
- The collection aggregation intentionally violates its business contract; two regression tests fail by design. Do not fix manually before demonstrating the agent.
- Data, documents and policy are synthetic; no production integration or customer data.
- JSONL logs are local telemetry, not a tamper-proof or distributed audit store.
- The demo API has no access control; bind to localhost only.
- Test fixtures are deterministic. AI evaluation on unseen prompts and failures is not yet implemented.
