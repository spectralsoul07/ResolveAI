import os,hmac
from dotenv import load_dotenv
load_dotenv()
# Local demonstration identities. Never use these default passwords on public deployment.
USERS={'requester':'requester','stakeholder':'stakeholder','stakeholder2':'stakeholder','engineer':'engineer','admin':'admin'}
def authenticate(user,password):
    if user not in USERS: return None
    default=f'{user}-demo' if os.getenv('RESOLVEAI_DEMO','1')=='1' else ''
    expected=os.getenv(f'RESOLVEAI_{user.upper()}_PASSWORD',default)
    if expected and hmac.compare_digest(password,expected): return USERS[user]
    return None
