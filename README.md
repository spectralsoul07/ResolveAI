# ResolveAI

Autonomous AI product and engineering agent for a synthetic collection-operations sandbox. ResolveAI gathers requirements, selects evidence-producing tools with Gemini, investigates bugs, proposes constrained patches, runs real regression tests, manages versioned PRDs and tracks human approvals and work items. It does not connect to production systems.

## Quick start (Windows PowerShell)

Python 3.10+ and a Gemini API key are required for live reasoning. Python 3.10.11 was used for the Windows validation. From the repository root:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
code .env
```

Set `GEMINI_API_KEY` privately and `GEMINI_MODEL` to an available model. The observed live demonstrations used `gemini-3.5-flash-lite`; model availability and quotas depend on the API project. Never commit `.env`.

```powershell
python -m sandbox.bootstrap
python -m streamlit run app.py --server.address 127.0.0.1
```

Open http://127.0.0.1:8501. Local-only demo accounts: `requester`, `engineer`, `stakeholder`, `stakeholder2`, `admin`; password `<username>-demo`. Do not expose these accounts publicly. For a non-demo deployment, disable demo mode and configure all five strong passwords. This prototype is not hardened for public production hosting.

## Architecture

- `app.py`: Streamlit UI, case selection, role-gated approvals, evidence and audit downloads.
- `agent/engine.py`: bounded model-driven action loop and authorized human decisions.
- `agent/llm.py`: Gemini JSON decisions and bounded transient-error retries.
- `agent/tools.py`: allowlisted investigation, patch, PRD, case and ticket operations.
- `agent/local_checks.py`: approved local regression and review preparation without additional model calls.
- `agent/store.py`: persistent SQLite cases and audit events.
- `sandbox/`: synthetic FastAPI app, ledger, source, calling policy and real tests.
- `knowledge/`: approved synthetic rules and historical examples.
- `evaluation/live_eval.py`: live model evaluation and explicit defective-patch injection.

See [architecture](docs/ARCHITECTURE.md), [decision log](docs/DECISION_LOG.md), [evaluation](docs/LIVE_EVALUATION_NOTES.md), [demo guide](docs/DEMO.md) and [limitations](docs/LIMITATIONS.md).

## Reproducible sandbox

The north team dashboard on 2026-12-12 reports INR 1,700 rather than INR 1,300 because the seeded SQL aggregation includes pending and failed payments. Approved business rules exclude those statuses but retain negative settled refunds. The calling policy intentionally blocks calls at 19:00 IST and later. The original source remains defective by design so reviewers can reproduce the investigation. Approved fixes are executed in per-case copies, not on production or the original fixture.

Optional API: `python -m uvicorn sandbox.api:app --host 127.0.0.1 --port 8000`; inspect http://127.0.0.1:8000/docs. The demo API has no authentication; keep it on localhost.

## Tests and evaluation

```powershell
python -m pytest tests -v
python -m pytest sandbox/tests/test_smoke.py -v
python -m pytest sandbox/tests/test_contracts.py -v
```

Observed Windows results: 21/21 agent, retry, local-check and evaluator tests passed; the original sandbox contract suite intentionally contains two failures and two passes. The baseline sandbox smoke suite previously passed 10/10 in the build environment. The controlled agent tests use scripted model decisions, not live model accuracy.

Live evaluation: `python -m evaluation.live_eval --only failure`, or omit `--only` for all five scenarios. Results are saved in `runtime/evaluation/`, including independent run databases. Live runs consume API quota. The improved individual failure run passed; the consolidated run passed 1/5, with seven HTTP 429 audit errors across three scenarios and two malformed JSON errors in the bug scenario. Manual demonstrations exercised all five scenarios with additional prompting where necessary; they do not represent fully autonomous success. See the saved JSON and evaluation notes for actual measurements.

## Local Docker deployment option

```powershell
docker build -t resolveai .
docker run --env-file .env -p 127.0.0.1:8501:8501 -v resolveai-data:/app/runtime resolveai
```

The Dockerfile is provided; Docker execution has not been verified. Local Streamlit execution has been verified on Windows. The application stores review diffs and metadata locally; automatic remote GitHub pull requests are not implemented. See the demo guide for an optional human-operated PR process.
