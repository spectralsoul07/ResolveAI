# Agent integration tests — observed build results
Command: `python -m pytest tests -q`
Result: **9 passed** (14.24 seconds on final workflow run).
Tests use a scripted model double with actual SQLite persistence, tools, patch creation and subprocess pytest. Coverage: correct patch, failed patch and recovery, failed retry escalation, compliance reclassification, PRD and conflicting decisions, role gates, invalid patch rejection, model failure persistence, duplicate linking.
These are integration tests, not evidence of live LLM accuracy. Run `python -m evaluation.live_eval` using your own Gemini key; report results as produced.
