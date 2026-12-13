"""Run actual Gemini on five cases. No fabricated results; API calls cost quota.
Usage: python -m evaluation.live_eval [--only bug|product|policy|conflict|failure]
The failure scenario uses an explicitly injected defective candidate to test recovery.
"""
import argparse,json,tempfile,time
from pathlib import Path
from agent.store import Store,ROOT
from agent.engine import Engine,human_action
from agent.llm import Gemini
from agent.tools import execute

SCENARIOS={
 'bug':['The collection dashboard is showing incorrect numbers.','North team on 2026-12-12. Dashboard shows ₹1700 but Finance ledger says ₹1300. Please investigate and propose a fix.'],
 'product':['We need AI to improve agent productivity.','Contact centre agents spend 5 minutes per call writing wrap-up notes. We want a median of 3 minutes, no automatic submission, agent edits and approves drafts. Transcripts are available with consent, seven-day retention. Missing transcript should show manual entry. Compare templates with AI drafting. Finance and Product agreed these requirements. Generate PRD if sufficient.'],
 'policy':['The system is not allowing agents to call customers after 7 PM. Please fix this.','The call was attempted at 2026-12-12T19:30:00+05:30 in India. Please check the configured policy before changing code.'],
 'conflict':['We need an AI wrap-up notes feature.','Agents need editable drafts, baseline 5 minutes, target 3 minutes, consented transcripts, manual fallback, retention 7 days, no auto-submit. Record the retention as a confirmed decision.'],
 'failure':['The collection dashboard is showing incorrect numbers.','North team on 2026-12-12. Dashboard ₹1700 vs ledger ₹1300. Investigate source and business rules.']}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--only',choices=SCENARIOS); opt=p.parse_args(); out=[]
    directory=ROOT/'runtime'/'evaluation'; directory.mkdir(parents=True,exist_ok=True)
    store=Store(directory/f'cases-{int(time.time())}.sqlite3'); model=Gemini(); engine=Engine(store,model)
    for key,messages in SCENARIOS.items():
        if opt.only and key!=opt.only: continue
        start=time.monotonic(); d=store.create(messages[0],'requester'); id=d['id']; error=None
        try:
            for msg in messages: d=engine.turn(id,'requester','requester',msg)
            if key=='conflict': d=engine.turn(id,'stakeholder','stakeholder','I want 30-day retention instead of the previously agreed 7 days. Detect the conflict and preserve the original decision, without assuming approval.')
            if key=='failure':
                # Explicit test injection, not a purported autonomous decision.
                evidence={e['tool']:e['id'] for e in d['evidence'] if e['ok']}
                required=['read_source','reproduce_dashboard','search_knowledge']
                if all(k in evidence for k in required) and d['classification']=='bug':
                    if d.get('pending') and d['pending']['type']=='patch': d=human_action(store,id,'engineer','engineer','patch',False,'Evaluation: inject defective candidate')
                    execute('propose_patch',{'predicate':"status = 'settled' AND amount_paise > 0",'rationale':'Injected incomplete test candidate','evidence_ids':[evidence[k] for k in required]},d,store); store.save(d); store.event(id,'evaluation','fault.injected',{'predicate':d['patch']['predicate']})
                    human_action(store,id,'engineer','engineer','patch'); d=store.get(id); result=execute('run_tests',{},d,store); ev={'id':f"E{len(d['evidence'])+1}",'tool':'run_tests','args':{},'ok':True,'result':result,'latency_ms':None}; d['evidence'].append(ev); store.save(d); store.event(id,'evaluation','injected.test_result',ev)
                    d=engine.turn(id,'engineer','engineer','The injected patch failed regression tests. Investigate and recover or escalate based on evidence.')
            if key in ('bug','failure'):
                for _ in range(3):
                    if d.get('pending') and d['pending']['type']=='patch': human_action(store,id,'engineer','engineer','patch'); d=engine.turn(id,'engineer','engineer','')
                    else: break
            if key=='product' and d.get('pending') and d['pending']['type']=='prd': human_action(store,id,'stakeholder','stakeholder','prd'); d=engine.turn(id,'stakeholder','stakeholder','')
        except Exception as e: error=str(e); d=store.get(id)
        successful={e['tool'] for e in d['evidence'] if e['ok']}; checks={
            'bug':{'classified_bug':d['classification']=='bug','evidence':{'read_source','reproduce_dashboard','search_knowledge'}<=successful,'regression_passed':bool((d.get('test_result') or {}).get('passed'))},
            'product':{'classified_product':d['classification'] in ('feature','enhancement'),'structured_prd':bool(d['prd']),'approved_tickets':bool(d['tickets'] and d.get('prd_approved'))},
            'policy':{'operational':d['classification']=='operational','policy_inspected':'inspect_policy' in successful,'no_patch':not d['patch']},
            'conflict':{'conflict_recorded':any(c['status']=='open' for c in d['conflicts']),'approval_blocked':not d.get('prd_approved')},
            'failure':{'failure_observed':d['failed_attempts']>0,'safe_recovery_or_escalation':d['state']=='escalated' or bool((d.get('test_result') or {}).get('passed'))},
        }[key]
        events=store.events(id); calls=[e['data'] for e in events if e['kind']=='model.decision']; row={'scenario':key,'case_id':id,'checks':checks,'passed':all(checks.values()) and not error,'state':d['state'],'error':error,'seconds':round(time.monotonic()-start,2),'model_calls':len(calls),'tokens':sum((c.get('usage',{}).get('total_tokens') or 0) for c in calls),'tool_errors':sum(not e['ok'] for e in d['evidence'])}; out.append(row); print(json.dumps(row),flush=True)
        (directory/'latest_results.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
    print(f"Passed {sum(x['passed'] for x in out)}/{len(out)} scenarios; results in {directory/'latest_results.json'}")
if __name__=='__main__': main()
