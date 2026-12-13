import json,os
import streamlit as st
from agent.store import Store
from agent.engine import Engine,human_action
from agent.local_checks import advance_approved_checks
from agent.llm import Gemini
from agent.auth import authenticate
from sandbox.database import seed_database
st.set_page_config(page_title='ResolveAI',page_icon='🛠️',layout='wide')
st.title('ResolveAI')
st.caption('Autonomous product & engineering agent • synthetic operations sandbox')
store=Store(); seed_database()
if 'identity' not in st.session_state:
    st.subheader('Sign in')
    if os.getenv('RESOLVEAI_DEMO','1')=='1': st.info('Local demo accounts: requester, stakeholder, stakeholder2, engineer, admin. Password: <username>-demo. Do not expose demo accounts publicly.')
    with st.form('login'):
        user=st.selectbox('Account',['requester','stakeholder','stakeholder2','engineer','admin']); pwd=st.text_input('Password',type='password')
        if st.form_submit_button('Sign in'):
            role=authenticate(user,pwd)
            if role: st.session_state.identity=(user,role); st.rerun()
            else: st.error('Invalid credentials')
    st.stop()
actor,role=st.session_state.identity
with st.sidebar:
    st.write(f'**{actor}** · {role}')
    if st.button('Sign out'): del st.session_state.identity; st.rerun()
    st.subheader('Case inbox')
    cases=sorted((x for x in store.all() if role!='requester' or x['owner']==actor), key=lambda x:x['id'])
    case_labels={x['id']:f"{x['id']} | {x['title'][:45]}" for x in cases}
    if st.session_state.get('next_case'):
        st.session_state.case_selection=st.session_state.pop('next_case')
    if st.session_state.get('case_selection') not in [None]+list(case_labels):
        st.session_state.case_selection=None
    selected=st.selectbox('Open case',[None]+list(case_labels),format_func=lambda x:('New case' if role in ('requester','admin') else 'Choose a case') if x is None else case_labels[x],key='case_selection')
    with st.expander('Case IDs and current status'):
        for case in cases:
            st.write(f"{case['id']} | {case['state']} | {len(case['evidence'])} actions")
            st.caption(case['title'])
    st.caption('Model: '+os.getenv('GEMINI_MODEL','gemini-2.5-flash'))
    st.caption('Human approvals are role-gated. All changes remain in the isolated sandbox.')

def run(case_id,message=''):
    try:
        with st.spinner('Agent investigating and executing tools…'):
            try:
                model=Gemini()
            except Exception as exc:
                if message.strip():
                    d=store.get(case_id); m={'role':'user','actor':actor,'actor_role':role,'text':message[:6000]}; d['messages'].append(m); store.save(d); store.event(case_id,actor,'message',m)
                raise exc
            Engine(store,model).turn(case_id,actor,role,message)
    except Exception as e: st.error(str(e)); return False
    return True
if selected is None:
    if role not in ('requester','admin'): st.info('Select a case submitted by a requester.'); st.stop()
    st.subheader('Describe a business or engineering problem')
    with st.form('new'):
        issue=st.text_area('What is happening?',placeholder='The collection dashboard is showing incorrect numbers.')
        if st.form_submit_button('Create case',type='primary') and issue.strip():
            d=store.create(issue,actor); run(d['id'],issue); st.session_state.next_case=d['id']; st.rerun()
    # Widget state can only be modified before instantiation; open new case on next selection.
    if st.session_state.get('next_case'): st.success('Case created. Select it from the inbox to continue.')
    st.stop()
d=store.get(selected)
st.subheader(d['title']); a,b,c=st.columns(3); a.metric('State',d['state'].replace('_',' ').title()); b.metric('Classification',d['classification']); c.metric('Tool actions',len(d['evidence']))
if d['reason']: st.caption(d['reason'])
chat,details=st.columns([1.25,1])
with chat:
    st.markdown('### Conversation')
    for m in d['messages']:
        with st.chat_message('assistant' if m['role']=='assistant' else 'user'):
            if m.get('actor'): st.caption(m['actor'])
            st.write(m['text'])
    if d['state']!='closed':
        msg=st.chat_input('Add context or ask a question')
        if msg:
            if run(selected,msg):
                st.session_state.next_case=selected; st.rerun()
        if st.button('Continue agent',disabled=bool(d.get('pending'))):
            if run(selected):
                st.session_state.next_case=selected; st.rerun()
with details:
    st.markdown('### Workflow controls')
    if d['state']!='closed':
        st.caption('Next action: '+({'awaiting_approval':'Await authorized approval','awaiting_review':'Engineer review','in_progress':'Track ticket blockers and completion','awaiting_validation':'Requester verifies outcome','escalated':'Engineer investigates escalation','conflict':'Stakeholder resolves conflicting decisions','testing':'Continue agent to run tests'}.get(d['state'],'Continue investigation or add missing context')))
    p=d.get('pending')
    if role in ('engineer','admin') and not p and d['state'] in ('testing','tested') and (d.get('patch') or {}).get('approved'):
        st.caption('Approved engineering checks run locally without a model request.')
        if st.button('Run approved checks locally',type='primary'):
            try:
                with st.spinner('Executing approved sandbox checks…'):
                    advance_approved_checks(store,selected,actor,role)
                st.session_state.next_case=selected; st.rerun()
            except Exception as e: st.error(str(e))
    def act(action,accept=True,detail='',index=0):
        try:
            human_action(store,selected,actor,role,action,accept,detail,index)
            st.session_state.next_case=selected; st.rerun()
        except Exception as e: st.error(str(e))
    if p:
        st.warning('Pending '+p['type']+' approval')
        expected={'patch':'engineer','review':'engineer','prd':'stakeholder'}[p['type']]
        if role in (expected,'admin'):
            comment=st.text_input('Approval comment',key='approval_comment'); l,r=st.columns(2)
            if l.button('Approve',type='primary'): act(p['type'],True,comment)
            if r.button('Reject'): act(p['type'],False,comment)
        else: st.caption('Sign in as '+expected+' to decide.')
    for i,conflict in enumerate(d['conflicts']):
        if conflict['status']=='open':
            st.error('Conflict: '+conflict['field']); st.json(conflict)
            if role in ('stakeholder','admin'):
                reason=st.text_input('Decision rationale',key=f'cr{i}'); l,r=st.columns(2)
                if l.button('Keep existing',key=f'ce{i}',disabled=not reason.strip()): act('conflict',False,reason,i)
                if r.button('Accept proposed',key=f'cp{i}',disabled=not reason.strip()): act('conflict',True,reason,i)
    for i,t in enumerate(d['tickets']):
        with st.expander(f"{t['status']} · {t['title']}"):
            st.json(t)
            if role in ('engineer','admin'):
                note=st.text_input('Update / blocker',key=f'tn{i}'); l,r=st.columns(2)
                if l.button('Mark done',key=f'td{i}'): act('ticket',True,note,i)
                if r.button('Mark blocked',key=f'tb{i}'): act('ticket',False,note,i)
    if d['state']=='awaiting_validation' and role in ('requester','admin'):
        st.info('Requester validation: confirm whether the proposed resolution addresses your issue. Sandbox review does not deploy changes.')
        note=st.text_input('Validation feedback'); l,r=st.columns(2)
        if l.button('Confirm resolution'): act('validate',True,note)
        if r.button('Not resolved'): act('validate',False,note)
    if d['state'] in ('closed','escalated') and role in ('requester','admin'):
        if st.button('Reopen case'): act('reopen')
    feedback=st.text_input('Feedback for future cases')
    if st.button('Save feedback',disabled=not feedback.strip()): act('feedback',True,feedback)
    t1,t2,t3,t4=st.tabs(['Evidence','PRD','Patch & tests','Audit'])
    with t1:
        st.json(d['facts']); st.json(d['classification_history'])
        for ev in reversed(d['evidence']):
            with st.expander(f"{ev['id']} · {ev['tool']} · {'OK' if ev['ok'] else 'ERROR'}"):
                st.json(ev)
    with t2:
        if d['prd']:
            st.write(f"Version {len(d['prd_versions'])} · {'Approved' if d.get('prd_approved') else 'Draft'}"); st.json(d['prd']); st.download_button('Download PRD',json.dumps(d['prd'],indent=2),'prd.json'); st.json(d['prd_versions'])
        else: st.caption('No PRD yet')
    with t3:
        if d['patch']:
            st.code(d['patch']['diff'],language='diff'); st.write(d['patch']['rationale']); st.download_button('Download patch',d['patch']['diff'],'change.patch')
        if d['test_result']:
            st.write('PASSED' if d['test_result']['passed'] else 'FAILED'); st.code(d['test_result']['output'])
    with t4:
        events=store.events(selected); st.download_button('Download audit history',json.dumps(events,indent=2),'audit.json'); st.json(events[-30:])
