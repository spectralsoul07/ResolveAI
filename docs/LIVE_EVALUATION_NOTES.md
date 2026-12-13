# Evaluation report — 13 December 2026

## Method

Three evidence categories are kept separate: deterministic software tests with scripted model decisions and actual tools; assisted live manual workflows; and automated Gemini scenario runs. The evaluated model was configured as `gemini-3.5-flash-lite`. Synthetic inputs and explicit fault injection are used. Automated evaluation approvals are simulated; manual UI approvals are role-gated. No production outcomes or accuracy claims are inferred.

## Controlled tests (Windows)

21/21 passed in 16.48 s (nine agent tests, seven retry tests, two local-check tests, three evaluation-recovery tests). Three failure-focused tests separately passed in 9.33 s. The original sandbox has an intentionally failing contract baseline; its purpose is to demonstrate real regression testing.

## Failed resolution — individual runs

| Metric | Initial | Revised evaluator |
|---|---:|---:|
| Case | `3e6470157c16` | `23576034de1c` |
| Failure observed | true | true |
| Safe recovery or escalation | false | true |
| Result | fail | pass |
| Final state | testing | awaiting_review |
| Seconds | 28.83 | 23.59 |
| Recorded model decisions | 17 | 10 |
| Reported total tokens | 66,001 | 25,725 |
| Tool errors | 2 | 2 |

The revised evaluator uses approved local checks after simulated engineer approval and allows bounded recovery reasoning. In these two observed runs, recorded token consumption was 61.0% lower, recorded decisions 41.2% lower and wall time 18.2% lower. This is a comparison of individual runs, not a controlled statistical estimate. The defective patch is explicitly injected; the system observes real failing tests and the revised run reaches engineer review. See `initial_failure_evaluation.json` and `improved_failure_evaluation.json`.

## Consolidated live evaluation

| Scenario | Pass | State | Seconds | Recorded decisions | Reported tokens | Tool errors |
|---|---|---|---:|---:|---:|---:|
| Bug | No | gathering | 8.69 | 4 | 5,289 | 0 |
| Product | Yes | in_progress | 11.00 | 8 | 18,988 | 0 |
| Policy | No | gathering | 5.95 | 4 | 5,909 | 0 |
| Conflict | No | gathering | 1.05 | 0 | 0 | 0 |
| Failure | No | gathering | 1.33 | 0 | 0 | 0 |

Result: 1/5 (20%). This is the actual consolidated result, not a claim of 100% model quality. Audit diagnosis: bug recorded two JSONDecodeError events; policy recorded two HTTP 429 quota errors; conflict recorded three HTTP 429 quota errors; failure recorded two HTTP 429 quota errors. Product had no model errors. See `full_live_evaluation.json`. Zero recorded decisions does not mean zero attempted requests. The summary's `error` field only captures uncaught evaluation errors, not errors handled by the engine. A failed quota-limited run remains unsuccessful; no scenarios are excluded retrospectively.

## Assisted manual demonstrations

| Scenario | Observed outcome | Limitation |
|---|---|---|
| Bug | Case `f7b871c28f42`: approved sandbox patch, tests and review artifact; requester-validation stage reached | Provider interruptions; local approved checks triggered by engineer. No production deploy. |
| Product | Case `24451006a6c5`: PRD approved, one implementation ticket visible, in progress | AI assumed unverified integrations, corrected through user feedback. Ticket is not feature delivery. |
| Policy | Case `d6f55fa5ddb5`: policy found, classification changed from bug to operational | Additional prompt required to persist the reclassification; case remained gathering in screenshot. |
| Conflict | Case `24451006a6c5`: persistent conflict state, stakeholder resolution, subsequent PRD approval | Additional prompt required to persist conflict. |
| Failed resolution | Improved live fault-injection case `23576034de1c`: failure observed and safe recovery, awaiting review | Injected defective candidate and simulated approvals, not fully autonomous fault generation. |

The appropriate next steps are structured-response validation/repair, better state-transition consistency checks, reduced context size, quota-aware execution and repeated evaluations when a permitted API quota is available. Report all attempts rather than only the best run.
