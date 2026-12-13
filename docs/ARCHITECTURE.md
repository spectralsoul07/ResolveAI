# Architecture and trust boundaries

```mermaid
flowchart TD
  U[Requester / Stakeholder / Engineer] --> UI[Streamlit authenticated session]
  UI --> E[Python Engine]
  E --> M[Gemini JSON next-action decision]
  M --> E
  E --> T[Allowlisted tool dispatcher]
  T --> S[(SQLite case state and audit)]
  T --> K[Knowledge and historical cases]
  T --> B[Sandbox source, ledger, logs and policy]
  UI --> H[Role-gated human decisions]
  H --> S
  H --> L[Approved local checks]
  L --> W[Per-case patch workspace and pytest]
  L --> S
  W --> R[Local review artifact]
  S --> UI
```

## Agent loop

The engine reads persistent case state, recent conversation and evidence, available tool schemas and actor role. Gemini returns one JSON next action (tool call or reply). The Python dispatcher validates tool arguments and state, invokes actual tools and persists results before the next decision. The model cannot directly execute shell commands, unrestricted SQL, arbitrary Python or human approval operations. Each turn permits at most 12 decisions and rejects repeated identical tool calls within that turn. Continuation resumes durable context. The recent-message/evidence windows bound item count, not total token count.

## Bug path

Investigate expected behavior and actual data; inspect source, reproduce discrepancy and retrieve approved rules. The patch tool accepts only a constrained predicate for the synthetic collection source and requires evidence. Engineer approval precedes testing. Tests run with trusted pytest files in a per-case copy; an approved local-check path runs tests and prepares a local review artifact without requiring a model call. Failed checks preserve failure evidence and return to investigation or escalation. Successful checks require engineer review and requester validation; the original source remains unchanged.

## Product path

Gather problem, users, baselines, goals, constraints and alternatives. Persist facts and versioned PRDs. Contradictions can be recorded with competing values; an authorized stakeholder selects a resolution with a rationale. An open recorded conflict blocks PRD approval. Formal approval is role- and version-checked. Tickets are local records, tracked through engineer status updates and requester validation; they are not actual integrations with external trackers.

## Reliability, memory and observability

SQLite persists cases, messages, facts, evidence, approval history, PRD versions and audit events. Historical case retrieval and user feedback support reuse; knowledge retrieval is lexical. The provider wrapper uses bounded backoff with jitter for transient 5xx responses, not quota or authentication errors. API/parse errors preserve state. Model decisions include reported token counts and latency; tool results include timing and success indicators. The live evaluator uses separate databases and retains run-specific reports.

## Trust boundaries and trade-offs

Demo roles are enforced in the application and human-action layer; no production identity provider or tenant isolation exists. Sandbox data and policy are fictional. The original FastAPI API is unauthenticated and local-only. Patch execution is a trusted temporary copy, not a hardened operating-system security sandbox. Model responses may misrepresent the state; audit events and persisted state are the authoritative evidence. No external production mutation, scheduled follow-up, or automated remote pull request is implemented. No secrets belong in Git, audit exports or screen recordings.
