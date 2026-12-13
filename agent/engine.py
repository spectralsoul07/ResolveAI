import json,time,os
from agent.store import now
from agent.tools import TOOLS,execute

ROLE={'requester':{'validate','reopen','feedback'},'stakeholder':{'prd','conflict','feedback'},'engineer':{'patch','review','ticket','feedback'},'admin':{'patch','review','prd','conflict','ticket','validate','reopen','feedback'}}

def human_action(store,id,actor,role,action,accept=True,detail='',index=0):
    if action not in ROLE.get(role,set()): raise PermissionError('Role not authorized')
    d=store.get(id); pending=d.get('pending') or {}
    if role=='requester' and actor!=d['owner']: raise PermissionError('Only requester can validate their case')
    if action in ('patch','review','prd'):
        if pending.get('type')!=action: raise ValueError('No matching pending approval')
        if action=='patch':
            if pending['id']!=d['patch']['id']: raise ValueError('Stale patch')
            d['patch']['approved']=accept; d['state']='testing' if accept else 'investigating'
        elif action=='review':
            if pending['id']!=d['patch']['id'] or not d['test_result']['passed']: raise ValueError('Stale review')
            d['review_approved']=accept; d['state']='reviewed' if accept else 'investigating'
        else:
            if pending['id']!=len(d['prd_versions']) or any(c['status']=='open' for c in d['conflicts']): raise ValueError('Stale PRD')
            d['prd_approved']=accept; d['state']='prd_approved' if accept else 'prd_draft'
        d['pending']=None
    elif action=='conflict':
        c=d['conflicts'][index]
        if c['status']!='open': raise ValueError('Already resolved')
        c.update(status='resolved',selected=c['proposed'] if accept else c['existing'],resolved_by=actor,reason_for_resolution=detail)
        d['facts'][c['field']]=c['selected']; d['prd_approved']=False; d['pending']=None; d['state']='conflict' if any(x['status']=='open' for x in d['conflicts']) else 'gathering'
    elif action=='ticket':
        t=d['tickets'][index]; t['status']='done' if accept else 'blocked'; t['update']=detail
    elif action=='validate':
        if d['state']!='awaiting_validation': raise ValueError('Not awaiting requester validation')
        d['state']='closed' if accept else 'gathering'; d['validation']={'accepted':accept,'detail':detail};
        if not accept: d['review_approved']=False
    elif action=='reopen':
        if d['state'] not in ('closed','escalated'): raise ValueError('Case is not closed or escalated')
        d['state']='gathering'; d['pending']=None; d['review_approved']=False
    elif action=='feedback': d['feedback'].append({'actor':actor,'detail':detail,'at':now()})
    entry={'action':action,'accepted':accept,'detail':detail,'index':index,'role':role}; d['messages'].append({'role':'human_event','actor':actor,'text':json.dumps(entry)}); store.save(d); store.event(id,actor,'human.'+action,entry); return d

class Engine:
    def __init__(self,store,model,max_steps=12): self.store=store; self.model=model; self.max_steps=max_steps
    def turn(self,id,actor,role,message):
        d=self.store.get(id)
        if role not in ROLE or (role=='requester' and actor!=d['owner']): raise PermissionError('Case access denied')
        if d['state']=='closed': raise ValueError('Reopen closed case before continuing')
        if message.strip():
            m={'role':'user','actor':actor,'actor_role':role,'text':message[:6000]}; d['messages'].append(m); self.store.save(d); self.store.event(id,actor,'message',m)
        seen=set(); reply=None; start=time.monotonic()
        for i in range(self.max_steps):
            # LLM receives durable state and actual results; external actions remain constrained by code.
            context={'case':{k:v for k,v in d.items() if k not in ('messages','evidence','prd_versions')},'messages':d['messages'][-35:],'evidence':d['evidence'][-24:],'tools':TOOLS,'actor_role':role,'step':i+1,'remaining_steps':self.max_steps-i}
            t=time.monotonic()
            try:
                decision=self.model.decide(context); self.store.event(id,'agent','model.decision',{'decision':decision,'latency_ms':round((time.monotonic()-t)*1000),'usage':getattr(self.model,'usage',{})})
                if decision.get('action')=='reply' and isinstance(decision.get('message'),str): reply=decision['message']; break
                if decision.get('action')!='tool': raise ValueError('Invalid action')
                name=decision['tool']; args=decision.get('args',{}); key=json.dumps([name,args],sort_keys=True)
                if key in seen: raise ValueError('Repeated identical tool call')
                seen.add(key)
            except Exception as e:
                self.store.event(id,'agent','model.error',{'error':type(e).__name__,'message':str(e)[:300]}); reply='Agent could not complete this turn. Your context is saved. Check the model configuration or retry using Continue.'; break
            t=time.monotonic(); ok=True
            try:
                if d.get('pending') and name not in ('record_facts','record_conflict','search_knowledge','search_cases','read_source','read_logs','inspect_payments','reproduce_dashboard','inspect_policy','reproduce_dialer'):
                    raise ValueError('Pending human approval; cannot change workflow until decision')
                result=execute(name,args,d,self.store)
            except Exception as e: ok=False; result={'error':type(e).__name__,'message':str(e)[:500]}
            ev={'id':f"E{len(d['evidence'])+1}",'tool':name,'args':args,'ok':ok,'result':result,'latency_ms':round((time.monotonic()-t)*1000)}; d['evidence'].append(ev); self.store.save(d); self.store.event(id,'agent','tool.result',ev)
            if ok and name in ('propose_patch','request_prd_approval','prepare_review'):
                reply=f"{name.replace('_',' ').capitalize()} completed. Human approval is required before proceeding. See the approval panel and evidence {ev['id']}."; break
            if ok and name in ('escalate','request_validation','link_duplicate'):
                reply=f"{name.replace('_',' ').capitalize()}: {d.get('resolution',{}).get('summary','See case details')}. Evidence: {ev['id']}."; break
        if reply is None: reply='Investigation reached its bounded step limit. Evidence is saved; select Continue to resume or escalate for review.'
        d['messages'].append({'role':'assistant','text':reply}); self.store.save(d); self.store.event(id,'agent','turn.complete',{'reply':reply,'latency_ms':round((time.monotonic()-start)*1000)}); return d
