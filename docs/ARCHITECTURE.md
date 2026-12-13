# Architecture — Phase 1

Local FastAPI HTTP application → business logic → read-only SQLite ledger.
The dialer evaluates a versioned JSON policy using timezone-aware timestamps.
API calls and the bootstrap reproduction append JSONL telemetry. Knowledge documents provide the expected business behaviour independently of the faulty implementation.

Planned, not yet implemented: LLM tool selection, persistent conversations and workflow state, agent RBAC and approval enforcement, isolated patch workspaces, test runner, Git PR integration, PRD versioning, conflict detection, follow-ups, AI evaluation and UI.

Trust boundary: the sandbox is synthetic and local only. Do not expose it on a public interface. The demo API itself has no authentication. Future agent tools must enforce scoped file and database access and require approvals where appropriate. No actual company systems are connected.

## Agent runtime
Streamlit -> authenticated actor -> Engine -> Gemini JSON next-action decision -> allowlisted tool dispatcher -> SQLite state / evidence / audit / synthetic business DB / isolated patch workspace. The model receives conversation history, facts, evidence and tool schemas and dynamically selects one action. It cannot directly execute shell commands, SQL, arbitrary Python, or approve its own changes. A maximum of 12 decisions per turn limits work; state survives restart. Tests run using trusted pytest files in a per-case copy. Approved local review bundle is separate from original source. Human decisions are authenticated and state/version checked. Product decisions are versioned, conflicts retained, tickets tracked and closure requires requester validation. Audit records model decisions, latency and available token counts.
