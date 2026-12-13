# ResolveAI — Phase 1

Starter sandbox for the Autonomous AI Product & Engineering Agent hiring assignment. This is not the final submission.

## Windows setup (PowerShell)

Open the extracted ResolveAI folder in VS Code. Use the PowerShell terminal.

```powershell
python --version
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m sandbox.bootstrap
python -m pytest sandbox/tests/test_smoke.py -q
python -m pytest sandbox/tests/test_contracts.py -q
```

Expected baseline: 10 smoke tests pass. Two contract tests fail, two pass. A deliberately broken aggregation reports INR 1,700 instead of INR 1,300 for north on 2026-12-12. The policy blocks calls at 19:30 IST by design. Do not fix the defect yet. The future agent will investigate and repair it. The tests use isolated temporary databases and logs, so they do not mutate the running sandbox.

## Run the sample API

```powershell
python -m uvicorn sandbox.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs in a browser. In a separate PowerShell terminal:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/dashboard/collections?day=2026-12-12&team=north'
Invoke-RestMethod 'http://127.0.0.1:8000/dialer/eligibility?at=2026-12-12T19%3A30%3A00%2B05%3A30'
Get-Content .\runtime\application.jsonl
```

Stop the server with Ctrl+C. Runtime files are ignored by Git and can be recreated with bootstrap. No API key is required yet.

## First Git milestone

```powershell
git --version
git init
git add .
git commit -m "Build reproducible collection and dialer sandbox with regression tests"
```

If Git requests your identity, configure your actual name and email locally, then rerun the commit. The ZIP does not contain fabricated commit history.

## Next phase

Implement persistent issue/conversation state and an LLM-driven, bounded tool execution loop. Use this sandbox as evidence, not hardcoded conversational responses. See `docs/ARCHITECTURE.md` and `docs/LIMITATIONS.md` for the boundary of the current implementation.
