from evaluation.live_eval import finish_bug_checks
from agent.engine import human_action
from test_agent import case, evidence, propose, ScriptedModel, tool
from agent.engine import Engine
import evaluation.live_eval as ev


def test_approved_recovery_patch_runs_without_model(case, monkeypatch):
    s, id = case
    evidence(s,id); propose(s,id,"status = 'settled'")
    d=human_action(s,id,'engineer','engineer','patch')
    calls=[]
    def local(store, case_id, actor, role):
        calls.append(case_id)
        state=store.get(case_id); state['test_result']={'passed':True}; state['state']='awaiting_review'; store.save(state); return state
    monkeypatch.setattr(ev,'advance_approved_checks',local)
    result=finish_bug_checks(s,Engine(s,ScriptedModel()),d,recovery=True)
    assert calls==[id] and result['test_result']['passed']
    assert not any(e['kind']=='model.error' for e in s.events(id))


def test_recovery_reasons_then_runs_approved_candidate(case, monkeypatch):
    s,id=case; d=evidence(s,id)
    d['failed_attempts']=1; d['state']='investigating'; s.save(d)
    def local(store, case_id, actor, role):
        state=store.get(case_id); assert state['patch']['approved']; state['test_result']={'passed':True}; state['state']='awaiting_review'; store.save(state); return state
    monkeypatch.setattr(ev,'advance_approved_checks',local)
    model=ScriptedModel(tool('propose_patch',predicate="status = 'settled'",rationale='Restore refunds',evidence_ids=['E2','E3','E4']))
    result=finish_bug_checks(s,Engine(s,model),d,recovery=True)
    assert result['test_result']['passed']
    assert any(e['kind']=='human.patch' for e in s.events(id))


def test_recovery_budget_does_not_fabricate_success(case):
    s,id=case; d=evidence(s,id); d['failed_attempts']=1; d['state']='investigating'; s.save(d)
    result=finish_bug_checks(s,Engine(s,ScriptedModel()),d,recovery=True,max_turns=2)
    assert result['state']=='investigating' and not result['test_result']
    assert len([e for e in s.events(id) if e['kind']=='model.error'])==2
