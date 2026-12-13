import pytest
from agent.store import Store
from agent.engine import Engine,human_action
from agent.tools import execute

class ScriptedModel:
    """Deterministic test double. Tests orchestration, not live LLM quality."""
    def __init__(self,*actions): self.actions=iter(actions)
    def decide(self,context): return next(self.actions)
def tool(name,**args): return {'action':'tool','tool':name,'args':args}
def reply(msg='Ready'): return {'action':'reply','message':msg}
@pytest.fixture
def case(tmp_path,monkeypatch):
    import agent.tools as tools
    monkeypatch.setattr(tools,'workdir',lambda d:tmp_path/'work'/d['id'])
    s=Store(tmp_path/'cases.sqlite3'); return s,s.create('Collection dashboard wrong','requester')['id']
def go(s,id,*actions): return Engine(s,ScriptedModel(*actions)).turn(id,'requester','requester','')
def evidence(s,id):
    return go(s,id,tool('classify',category='bug',reason='Wrong totals',evidence_ids=[]),tool('read_source',file='collection_dashboard.py'),tool('reproduce_dashboard',day='2026-12-12',team='north'),tool('search_knowledge',query='collection settled refund'),reply())
def propose(s,id,predicate): return go(s,id,tool('propose_patch',predicate=predicate,rationale='Status filter',evidence_ids=['E2','E3','E4']))
def test_bug_success_and_validation(case):
    s,id=case; d=evidence(s,id); assert d['evidence'][2]['result']['difference_paise']==40000
    d=propose(s,id,"status = 'settled'"); assert d['pending']['type']=='patch'
    with pytest.raises(PermissionError): human_action(s,id,'requester','requester','patch')
    human_action(s,id,'engineer','engineer','patch'); d=go(s,id,tool('run_tests'),tool('prepare_review')); assert d['test_result']['passed']; assert d['pending']['type']=='review'
    human_action(s,id,'engineer','engineer','review'); d=go(s,id,tool('request_validation',summary='Validated sandbox fix')); assert d['state']=='awaiting_validation'
    d=human_action(s,id,'requester','requester','validate'); assert d['state']=='closed'; assert Store(s.path).get(id)['state']=='closed'
    assert human_action(s,id,'requester','requester','reopen')['state']=='gathering'
def test_failure_recovery(case):
    s,id=case; evidence(s,id); propose(s,id,"status = 'settled' AND amount_paise > 0"); human_action(s,id,'engineer','engineer','patch')
    d=go(s,id,tool('run_tests'),tool('prepare_review'),reply()); assert not d['test_result']['passed']; assert d['failed_attempts']==1; assert not d['evidence'][-1]['ok']
    d=propose(s,id,"status = 'settled'"); assert d['pending']['type']=='patch'; human_action(s,id,'engineer','engineer','patch'); d=go(s,id,tool('run_tests'),tool('prepare_review')); assert d['test_result']['passed']
def test_failure_escalates(case):
    s,id=case; evidence(s,id); propose(s,id,"status = 'settled' AND amount_paise > 0"); human_action(s,id,'engineer','engineer','patch'); go(s,id,tool('run_tests'),reply()); propose(s,id,"status != 'failed'"); human_action(s,id,'engineer','engineer','patch'); d=go(s,id,tool('run_tests'),tool('escalate',reason='Both patches fail',next_steps=['Engineer inspect regression'])); assert d['state']=='escalated'; assert d['failed_attempts']==2

def test_policy_reclassification(case):
    s,id=case; d=go(s,id,tool('classify',category='bug',reason='Initial report',evidence_ids=[]),tool('inspect_policy'),tool('reproduce_dialer',at='2026-12-12T19:30:00+05:30'),tool('classify',category='operational',reason='Approved rule',evidence_ids=['E2','E3']),tool('request_validation',summary='Intentional policy')); assert d['classification']=='operational'; assert len(d['classification_history'])==2; assert d['evidence'][2]['result']['allowed'] is False

def prd(): return {'problem':'Slow wrap-up','users':['agents'],'business_impact':'Less time for calls','baseline':'5 minutes per call','goals':['reduce wrap-up'],'alternatives':['templates','AI draft'],'requirements':['editable draft'],'acceptance_criteria':['agent confirms draft'],'success_metrics':['median wrap-up time'],'edge_cases':['no transcript'],'dependencies':['transcripts'],'open_questions':[]}
def test_product_workflow_and_conflict(case):
    s,id=case; d=go(s,id,tool('classify',category='feature',reason='New capability',evidence_ids=[]),tool('record_facts',facts={'retention':'7 days'}),tool('save_prd',prd=prd()),tool('request_prd_approval')); assert d['pending']['type']=='prd'
    d=go(s,id,tool('record_facts',facts={'retention':'30 days'}),reply()); assert d['facts']['retention']=='7 days'; assert d['conflicts'][0]['status']=='open'; assert d['pending'] is None
    with pytest.raises(PermissionError): human_action(s,id,'engineer','engineer','conflict')
    human_action(s,id,'stakeholder','stakeholder','conflict',False,'Privacy'); p=prd(); p['requirements'].append('7 day retention'); d=go(s,id,tool('save_prd',prd=p),tool('request_prd_approval')); assert len(d['prd_versions'])==2
    human_action(s,id,'stakeholder','stakeholder','prd'); d=go(s,id,tool('create_tickets',tickets=[{'title':'Draft UI','description':'Build editable draft','acceptance_criteria':['editable'],'dependencies':[]}]),reply()); assert d['state']=='in_progress'
    human_action(s,id,'engineer','engineer','ticket',False,'Missing transcripts'); assert s.get(id)['tickets'][0]['status']=='blocked'; human_action(s,id,'engineer','engineer','ticket',True); d=go(s,id,tool('request_validation',summary='Tickets complete')); assert d['state']=='awaiting_validation'

def test_unauthorized_patch_and_invalid_predicate(case):
    s,id=case; evidence(s,id); d=propose(s,id,"1=1; DROP TABLE payments"); assert not d['evidence'][-1]['ok']; assert not d['patch']; d=go(s,id,tool('run_tests'),reply()); assert not d['evidence'][-1]['ok']
def test_model_failure_preserves_context(case):
    s,id=case; d=Engine(s,ScriptedModel()).turn(id,'requester','requester','New context'); assert d['messages'][0]['text']=='New context'; assert 'saved' in d['messages'][-1]['text']; assert any(e['kind']=='model.error' for e in s.events(id))
def test_duplicate_link(case):
    s,id=case; other=s.create('Previous collection issue','requester'); d=go(s,id,tool('search_cases',query='collection issue'),tool('link_duplicate',case_id=other['id'],reason='Confirmed same issue')); assert d['duplicate_of']==other['id']; assert d['classification']=='duplicate'
def test_non_owner_and_role(case):
    s,id=case
    with pytest.raises(PermissionError): Engine(s,ScriptedModel()).turn(id,'other','requester','hello')
    with pytest.raises(PermissionError): human_action(s,id,'requester','requester','prd')
