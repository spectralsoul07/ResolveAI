import json, sqlite3, uuid
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]

def now(): return datetime.now(timezone.utc).isoformat()

class Store:
    def __init__(self, path=None):
        self.path = Path(path or ROOT/'runtime'/'agent.sqlite3')
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY, title TEXT, owner TEXT, state TEXT, updated TEXT, data TEXT);
            CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT, at TEXT, actor TEXT, kind TEXT, data TEXT);''')
    def connect(self): return sqlite3.connect(self.path, timeout=15)
    def create(self, title, owner):
        d={'id':uuid.uuid4().hex[:12], 'title':title[:100], 'owner':owner,'state':'gathering','classification':'unclassified','reason':'','facts':{},'prd':None,'prd_versions':[], 'conflicts':[], 'tickets':[], 'pending':None,'patch':None,'test_result':None,'messages':[], 'feedback':[], 'classification_history':[], 'evidence':[], 'failed_attempts':0, 'resolution':None}
        self.save(d); self.event(d['id'],owner,'case.created',{'title':title}); return d
    def save(self,d):
        with self.connect() as c: c.execute('INSERT OR REPLACE INTO cases VALUES(?,?,?,?,?,?)',(d['id'],d['title'],d['owner'],d['state'],now(),json.dumps(d,ensure_ascii=False)))
    def get(self,id):
        with self.connect() as c: r=c.execute('SELECT data FROM cases WHERE id=?',(id,)).fetchone()
        if not r: raise ValueError('Case not found')
        return json.loads(r[0])
    def all(self):
        with self.connect() as c: return [json.loads(r[0]) for r in c.execute('SELECT data FROM cases ORDER BY updated DESC')]
    def event(self,id,actor,kind,data):
        with self.connect() as c: c.execute('INSERT INTO events(case_id,at,actor,kind,data) VALUES(?,?,?,?,?)',(id,now(),actor,kind,json.dumps(data,ensure_ascii=False)))
    def events(self,id):
        with self.connect() as c: return [{'seq':r[0],'at':r[1],'actor':r[2],'kind':r[3],'data':json.loads(r[4])} for r in c.execute('SELECT seq,at,actor,kind,data FROM events WHERE case_id=? ORDER BY seq',(id,))]
