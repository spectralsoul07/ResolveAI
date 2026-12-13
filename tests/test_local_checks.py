import pytest
from agent.local_checks import advance_approved_checks
from agent.engine import human_action
from test_agent import case, evidence, propose


def test_local_success(case):
    s, id = case
    evidence(s,id); propose(s,id,"status = 'settled'")
    with pytest.raises(ValueError): advance_approved_checks(s,id,'engineer','engineer')
    human_action(s,id,'engineer','engineer','patch')
    with pytest.raises(PermissionError): advance_approved_checks(s,id,'requester','requester')
    d = advance_approved_checks(s,id,'engineer','engineer')
    assert d['test_result']['passed'] and d['pending']['type']=='review'
    assert d['evidence'][-1]['execution_mode']=='deterministic_local'
    with pytest.raises(ValueError): advance_approved_checks(s,id,'engineer','engineer')


def test_local_failed_patch(case):
    s,id=case
    evidence(s,id); propose(s,id,"status = 'settled' AND amount_paise > 0")
    human_action(s,id,'engineer','engineer','patch')
    d=advance_approved_checks(s,id,'engineer','engineer')
    assert not d['test_result']['passed'] and d['failed_attempts']==1
    assert d['state']=='investigating' and not d['pending']
    assert d['evidence'][-1]['tool']=='run_tests'
