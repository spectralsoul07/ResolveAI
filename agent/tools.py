import json, os, re, shutil, subprocess, sys, difflib, hashlib
from pathlib import Path
from datetime import datetime
from collections import Counter
from sandbox.database import seed_database,get_payment_rows
from sandbox.dialer import load_policy,call_eligibility
from sandbox.collection_dashboard import collection_total
from agent.store import ROOT, now
from sandbox.audit import log_event

SOURCE=ROOT/'sandbox'/'collection_dashboard.py'
FILES={'collection_dashboard.py':SOURCE,'dialer.py':ROOT/'sandbox'/'dialer.py','database.py':ROOT/'sandbox'/'database.py','api.py':ROOT/'sandbox'/'api.py','policies.json':ROOT/'sandbox'/'policies.json'}
TOOLS={
 'classify':'category (bug|feature|enhancement|operational|duplicate), reason, evidence_ids (list); provisional allowed',
 'record_facts':'facts (object of confirmed details; do not overwrite conflicting values)',
 'search_knowledge':'query (string)', 'search_cases':'query (string)',
 'read_source':'file (collection_dashboard.py|dialer.py|database.py|api.py|policies.json)',
 'read_logs':'limit (integer up to 30)', 'inspect_payments':'day (YYYY-MM-DD), team (string)',
 'reproduce_dashboard':'day, team', 'inspect_policy':'no arguments', 'reproduce_dialer':'at (ISO timestamp with timezone)',
 'propose_patch':'predicate (status = \'settled\' or other simple status filter optionally AND amount_paise > 0), rationale, evidence_ids; requests engineer approval',
 'run_tests':'no arguments; engineer-approved isolated patch only',
 'prepare_review':'no arguments; passing tests only; generates local review bundle',
 'save_prd':'prd object with problem, users, business_impact, baseline, goals, alternatives, requirements, acceptance_criteria, success_metrics, edge_cases, dependencies, open_questions; no invented targets',
 'record_conflict':'field, existing, proposed, reason', 'request_prd_approval':'no arguments',
 'create_tickets':'tickets (list of objects with title, description, acceptance_criteria, dependencies); approved PRD only',
 'link_duplicate':'case_id, reason', 'escalate':'reason, next_steps (list)',
 'request_validation':'summary (string); requires evidence or completed tickets', 'reply':'not a tool; use reply action'}

def score(a,b):
    x=set(re.findall(r'[a-z0-9]+',a.lower())); y=set(re.findall(r'[a-z0-9]+',b.lower())); return len(x&y)/max(1,len(x|y))

def require_ids(d,ids):
    if not isinstance(ids,list) or not ids or not set(ids)<=set(x['id'] for x in d['evidence']): raise ValueError('Valid evidence IDs required')

def workdir(d): return ROOT/'runtime'/'workspaces'/d['id']

def execute(name,a,d,store):
    if name not in TOOLS or name=='reply': raise ValueError('Unknown tool')
    if not isinstance(a,dict): raise ValueError('Arguments must be an object')
    if name=='classify':
        cat=a['category']; assert cat in ('bug','feature','enhancement','operational','duplicate')
        ids=a.get('evidence_ids',[])
        if ids: require_ids(d,ids)
        if cat=='duplicate' and not d.get('duplicate_of'): raise ValueError('Link a verified duplicate first')
        d['classification_history'].append({'from':d['classification'],'to':cat,'reason':a['reason'],'evidence_ids':ids,'at':now()}); d['classification']=cat; d['reason']=a['reason']; return d['classification_history'][-1]
    if name=='record_facts':
        for k,v in a['facts'].items():
            if k in d['facts'] and d['facts'][k]!=v:
                c={'field':k,'existing':d['facts'][k],'proposed':v,'reason':'New conflicting claim','status':'open'}
                if c not in d['conflicts']: d['conflicts'].append(c)
                d['pending']=None; d['prd_approved']=False; d['state']='conflict'
            else: d['facts'][k]=v
        return {'facts':d['facts'],'conflicts':d['conflicts']}
    if name=='search_knowledge':
        docs=[{'document':p.name,'text':p.read_text(encoding='utf-8')} for p in (ROOT/'knowledge').glob('*.md')]
        docs.sort(key=lambda x:score(a['query'],x['text']),reverse=True); return docs[:3]
    if name=='search_cases':
        rows=[{'id':x['id'],'title':x['title'],'state':x['state'],'classification':x['classification'],'resolution':x['resolution'] if x['state']=='closed' else None,'feedback':x['feedback'] if x['state']=='closed' else []} for x in store.all() if x['id']!=d['id'] and x['owner']==d['owner']]
        return sorted(rows,key=lambda x:score(a['query'],x['title']),reverse=True)[:5]
    if name=='read_source': return {'file':a['file'],'text':FILES[a['file']].read_text(encoding='utf-8')}
    if name=='read_logs':
        p=ROOT/'runtime'/'application.jsonl'; return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()[-max(1,min(30,int(a.get('limit',15)))):]] if p.exists() else []
    if name in ('inspect_payments','reproduce_dashboard'):
        day=datetime.strptime(a['day'],'%Y-%m-%d').date().isoformat(); team=str(a['team'])[:40]; seed_database(); rows=get_payment_rows(day,team)
        if name=='inspect_payments': return {'rows':rows,'status_totals_paise':{s:sum(r['amount_paise'] for r in rows if r['status']==s) for s in ('settled','pending','failed')}}
        actual=collection_total(day,team); expected=sum(r['amount_paise'] for r in rows if r['status']=='settled'); log_event('agent.reproduction',day=day,team=team,reported_paise=actual,ledger_settled_paise=expected); return {'day':day,'team':team,'reported_paise':actual,'expected_paise':expected,'difference_paise':actual-expected}
    if name=='inspect_policy': return load_policy()
    if name=='reproduce_dialer': return call_eligibility(datetime.fromisoformat(a['at']))
    if name=='propose_patch':
        if d['classification']!='bug' or d.get('pending'): raise ValueError('Bug classification and no pending approval required')
        require_ids(d,a['evidence_ids']); kinds={x['tool'] for x in d['evidence'] if x['id'] in a['evidence_ids'] and x.get('ok',True)}
        if not {'read_source','reproduce_dashboard','search_knowledge'}<=kinds: raise ValueError('Need source, reproduction and approved business rule evidence')
        pred=a['predicate'].strip()
        if not re.fullmatch(r"status (?:=|!=) '(?:settled|pending|failed)'(?: AND amount_paise > 0)?",pred): raise ValueError('Only constrained sandbox status predicate is supported')
        if d['failed_attempts']>=2: raise ValueError('Retry limit reached; escalate')
        if pred in d.get('failed_predicates',[]): raise ValueError('Do not retry failed predicate')
        src=SOURCE.read_text(encoding='utf-8'); old='FROM payments WHERE business_date = ? AND team = ?'; assert src.count(old)==1
        revised=src.replace(old,old+' AND '+pred); diff=''.join(difflib.unified_diff(src.splitlines(True),revised.splitlines(True),fromfile='a/sandbox/collection_dashboard.py',tofile='b/sandbox/collection_dashboard.py'))
        d['review_approved']=False; d['patch']={'predicate':pred,'rationale':a['rationale'],'evidence_ids':a['evidence_ids'],'source_hash':hashlib.sha256(src.encode()).hexdigest(),'diff':diff,'approved':False,'id':hashlib.sha256(diff.encode()).hexdigest()[:12]}; d['test_result']=None; d['pending']={'type':'patch','id':d['patch']['id']}; d['state']='awaiting_approval'; return {'diff':diff,'approval_required':True}
    if name=='run_tests':
        p=d.get('patch') or {}; 
        if not p.get('approved') or d.get('pending') or d['state']!='testing': raise ValueError('Engineer approval required')
        src=SOURCE.read_text(encoding='utf-8'); assert hashlib.sha256(src.encode()).hexdigest()==p['source_hash']
        wd=workdir(d); wd.mkdir(parents=True,exist_ok=True); shutil.copytree(ROOT/'sandbox',wd/'sandbox',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
        dest=wd/'sandbox'/'collection_dashboard.py'; dest.write_text(src.replace('FROM payments WHERE business_date = ? AND team = ?','FROM payments WHERE business_date = ? AND team = ? AND '+p['predicate']),encoding='utf-8')
        env=os.environ.copy(); env.pop('GEMINI_API_KEY',None); env.pop('GOOGLE_API_KEY',None); env['RESOLVEAI_DB']=str(wd/'runtime'/'collections.sqlite3'); env['PYTHONPATH']=str(wd)
        try:
            r=subprocess.run([sys.executable,'-m','pytest','sandbox/tests','-q','--disable-warnings'],cwd=wd,env=env,capture_output=True,text=True,timeout=60); result={'passed':r.returncode==0,'exit_code':r.returncode,'output':(r.stdout+r.stderr)[-10000:],'patch_id':p['id']}
        except subprocess.TimeoutExpired: result={'passed':False,'exit_code':124,'output':'Test timeout','patch_id':p['id']}
        d['test_result']=result; d['state']='tested' if result['passed'] else 'investigating'
        if not result['passed']:
            d['failed_attempts']+=1; d.setdefault('failed_predicates',[]).append(p['predicate']); p['approved']=False; shutil.rmtree(wd/'sandbox',ignore_errors=True)
        return result
    if name=='prepare_review':
        p=d.get('patch') or {}; t=d.get('test_result') or {}
        if not t.get('passed') or t.get('patch_id')!=p.get('id') or not p.get('approved') or d['state']!='tested': raise ValueError('Passing current approved patch required')
        wd=workdir(d); (wd/'change.patch').write_text(p['diff'],encoding='utf-8'); review={'case':d['id'],'patch':p,'tests':t,'status':'local review artifact; no remote PR or deployment'}; (wd/'review.json').write_text(json.dumps(review,indent=2),encoding='utf-8'); d['state']='awaiting_review'; d['pending']={'type':'review','id':p['id']}; return {'review':review['status'],'files':['change.patch','review.json']}
    if name=='save_prd':
        if d['classification'] not in ('feature','enhancement'): raise ValueError('Product classification required')
        if any(c['status']=='open' for c in d['conflicts']): raise ValueError('Resolve open conflicts first')
        prd=a['prd']; required={'problem','users','business_impact','baseline','goals','alternatives','requirements','acceptance_criteria','success_metrics','edge_cases','dependencies','open_questions'}
        if not isinstance(prd,dict) or not required<=prd.keys(): raise ValueError('Missing PRD fields: '+str(required-set(prd)))
        if d['prd']==prd: return {'version':len(d['prd_versions']),'unchanged':True}
        d['prd_versions'].append({'version':len(d['prd_versions'])+1,'at':now(),'prd':prd}); d['prd']=prd; d['prd_approved']=False; d['pending']=None; d['state']='prd_draft'; return {'version':len(d['prd_versions']),'prd':prd}
    if name=='record_conflict':
        c={k:a[k] for k in ('field','existing','proposed','reason')}; c['status']='open'; d['conflicts'].append(c); d['pending']=None; d['prd_approved']=False; d['state']='conflict'; return c
    if name=='request_prd_approval':
        if not d['prd'] or any(c['status']=='open' for c in d['conflicts']): raise ValueError('PRD and resolved conflicts required')
        if d['prd'].get('open_questions'): raise ValueError('Resolve PRD open questions first')
        d['pending']={'type':'prd','id':len(d['prd_versions'])}; d['state']='awaiting_approval'; return d['pending']
    if name=='create_tickets':
        if not d.get('prd_approved') or d.get('pending') or any(c['status']=='open' for c in d['conflicts']): raise ValueError('Approved PRD required')
        if any(t.get('prd_version')==len(d['prd_versions']) for t in d['tickets']): raise ValueError('Tickets already exist for current version')
        tickets=a['tickets']; assert isinstance(tickets,list) and 0<len(tickets)<=10
        for t in tickets:
            if not {'title','description','acceptance_criteria','dependencies'}<=t.keys(): raise ValueError('Missing ticket fields')
        for t in tickets: d['tickets'].append({**t,'id':f"{d['id']}-{len(d['tickets'])+1}",'status':'open','prd_version':len(d['prd_versions'])})
        d['state']='in_progress'; return d['tickets']
    if name=='link_duplicate':
        other=store.get(a['case_id']); assert other['id']!=d['id'] and other['owner']==d['owner']; d['duplicate_of']=other['id']; d['classification']='duplicate'; d['reason']=a['reason']; d['state']='awaiting_validation'; d['resolution']={'summary':a['reason'],'linked_case':other['id']}; return {'linked':other['id'],'state':other['state']}
    if name=='escalate':
        d['pending']=None; d['state']='escalated'; d['resolution']={'summary':a['reason'],'next_steps':a['next_steps'],'evidence_ids':[x['id'] for x in d['evidence']],'failed_attempts':d['failed_attempts']}; return d['resolution']
    if name=='request_validation':
        if d['classification']=='bug' and not d.get('review_approved'): raise ValueError('Bug review approval required')
        if d['classification'] in ('feature','enhancement') and (not d['tickets'] or any(t['status']!='done' for t in d['tickets'])): raise ValueError('Tickets must be complete')
        if d['classification']=='operational' and not any(x['tool']=='inspect_policy' and x['ok'] for x in d['evidence']): raise ValueError('Policy evidence required')
        d['resolution']={'summary':a['summary'],'evidence_ids':[x['id'] for x in d['evidence']]}; d['state']='awaiting_validation'; return d['resolution']
    raise ValueError('Unsupported tool')
