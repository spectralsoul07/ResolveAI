# Known limitations — Phase 1

- This is a working sample application, not the finished AI platform. No LLM, UI, agent memory, authentication, RBAC, approval flow, PR integration or automatic recovery yet.
- The collection aggregation intentionally violates its business contract; two regression tests fail by design. Do not fix manually before demonstrating the agent.
- Data, documents and policy are synthetic; no production integration or customer data.
- JSONL logs are local telemetry, not a tamper-proof or distributed audit store.
- The demo API has no access control; bind to localhost only.
- Test fixtures are deterministic. AI evaluation on unseen prompts and failures is not yet implemented.

## Agent MVP limitations
- No live Gemini API credential in build environment; model quality must be measured locally. Streamlit and Gemini SDK not installed in build environment, so full UI/API integration is not runtime-verified there.
- Local review patch and JSON are not a GitHub pull request. No production change, real external tracker, email notification, or automatic scheduler. Follow-up is in-app and user-triggered.
- Patching is intentionally limited to a constrained SQL status predicate in one synthetic source file. Other bugs are investigated or escalated, not autonomously fixed. Test subprocess is a trusted local copy, not an OS security sandbox.
- Single-organization demo with five fixed accounts. Passwords must be replaced for deployment; no enterprise SSO, tenant isolation, concurrent write protection, or tamper-proof audit.
- Knowledge retrieval is lexical and small-scale. Historical reuse depends on available cases; no fine-tuning, automatic document freshness guarantees or semantic vector store.
- Model can ask unnecessary questions or produce incomplete/incorrect interpretations. Code enforces approval, patch and test gates, but not every semantic judgment. PRD quality and conflict detection remain LLM-dependent.
- No real feature delivery validation; human ticket and outcome confirmations stand in for external engineering systems. No production monitoring or automatic rollback of production (never deployed).
