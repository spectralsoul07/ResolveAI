# Architecture — Phase 1

Local FastAPI HTTP application → business logic → read-only SQLite ledger.
The dialer evaluates a versioned JSON policy using timezone-aware timestamps.
API calls and the bootstrap reproduction append JSONL telemetry. Knowledge documents provide the expected business behaviour independently of the faulty implementation.

Planned, not yet implemented: LLM tool selection, persistent conversations and workflow state, agent RBAC and approval enforcement, isolated patch workspaces, test runner, Git PR integration, PRD versioning, conflict detection, follow-ups, AI evaluation and UI.

Trust boundary: the sandbox is synthetic and local only. Do not expose it on a public interface. The demo API itself has no authentication. Future agent tools must enforce scoped file and database access and require approvals where appropriate. No actual company systems are connected.
