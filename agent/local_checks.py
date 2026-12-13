"""Deterministic approved engineering steps, independent of model availability."""
import time
from agent.tools import execute


def advance_approved_checks(store, case_id, actor, role):
    if role not in ('engineer', 'admin'):
        raise PermissionError('Engineer or admin required')
    d = store.get(case_id)
    if d.get('pending') or not (d.get('patch') or {}).get('approved') or d['state'] not in ('testing', 'tested'):
        raise ValueError('An approved patch awaiting tests or review preparation is required')
    store.event(case_id, actor, 'local_checks.requested', {'state': d['state']})
    steps = ['run_tests', 'prepare_review'] if d['state'] == 'testing' else ['prepare_review']
    for name in steps:
        start = time.monotonic()
        try:
            result = execute(name, {}, d, store)
            ok = True
        except Exception as exc:
            result = {'error': type(exc).__name__, 'message': str(exc)[:500]}
            ok = False
        ev = {'id': f"E{len(d['evidence'])+1}", 'tool': name, 'args': {}, 'ok': ok, 'result': result,
              'latency_ms': round((time.monotonic()-start)*1000), 'execution_mode': 'deterministic_local'}
        d['evidence'].append(ev)
        store.save(d)
        store.event(case_id, 'system', 'tool.result', ev)
        if not ok or (name == 'run_tests' and not result['passed']):
            reply = 'Local engineering checks stopped. Inspect the recorded test results or tool error before continuing investigation.'
            break
    else:
        reply = 'Approved sandbox tests passed and the local review artifact is ready. Engineer review is required; no production deployment occurred.'
    d['messages'].append({'role': 'assistant', 'text': reply})
    store.save(d)
    store.event(case_id, 'system', 'local_checks.complete', {'reply': reply})
    return d
