# Actual sandbox verification

Executed in the build environment with Python 3.13.5, FastAPI 0.128.2 and pytest 9.0.2.

- Original sandbox smoke tests: 10 passed.
- Original business contracts: 2 failed, 2 passed (expected seeded bug).
- Temporary copy with a correct settled-only aggregation: 4 contract tests passed.
- Temporary copy with an incomplete fix that also excludes negative amounts: 1 failed, 3 passed.

The delivered sandbox retains the original defect. Patch experiments were performed in a temporary copy. These are software baseline tests, not AI evaluation results. Windows execution and a live LLM integration have not yet been verified.
