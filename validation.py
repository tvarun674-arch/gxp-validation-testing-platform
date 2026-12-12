import sqlite3,json,hashlib
from contextlib import contextmanager
class Validation:
    def __init__(self,path):
        self.path=path
        with self.db() as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS requirements(id TEXT PRIMARY KEY,kind TEXT NOT NULL,description TEXT NOT NULL,parent TEXT REFERENCES requirements(id),severity INTEGER,likelihood INTEGER);
CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY,req TEXT REFERENCES requirements(id),phase TEXT,actual TEXT,expected TEXT);
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY,case_id TEXT REFERENCES cases(id),passed INTEGER,evidence TEXT,digest TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS defects(id INTEGER PRIMARY KEY,run INTEGER UNIQUE REFERENCES runs(id),status TEXT, resolution TEXT);
CREATE TABLE IF NOT EXISTS qualifications(phase TEXT PRIMARY KEY,document TEXT);
""")
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON")
        try:
            with c: yield c
        finally: c.close()
    def requirement(self,id,kind,description,severity,likelihood,parent=None):
        if not all(isinstance(x,str) and x.strip() for x in (id,description)) or kind not in ("URS","FRS") or any(type(x) is not int or not 1<=x<=5 for x in (severity,likelihood)): raise ValueError("Invalid requirement")
        with self.db() as c:
            if kind=="FRS" and not c.execute("SELECT 1 FROM requirements WHERE id=? AND kind='URS'",(parent,)).fetchone(): raise ValueError("FRS requires URS parent")
            if kind=="URS" and parent is not None: raise ValueError("URS cannot have parent")
            c.execute("INSERT INTO requirements VALUES(?,?,?,?,?,?)",(id,kind,description,parent,severity,likelihood))
        return {"id":id,"risk":severity*likelihood}
    def case(self,id,req,phase,actual,expected):
        if phase not in ("IQ","OQ","PQ") or not isinstance(id,str) or not id.strip(): raise ValueError("Invalid case")
        with self.db() as c: c.execute("INSERT INTO cases VALUES(?,?,?,?,?)",(id,req,phase,json.dumps(actual,sort_keys=True),json.dumps(expected,sort_keys=True)))
        return {"id":id}
    def execute(self,id,actual=None):
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            t=c.execute("SELECT * FROM cases WHERE id=?",(id,)).fetchone()
            if t is None: raise ValueError("Unknown case")
            observed=t["actual"] if actual is None else json.dumps(actual,sort_keys=True)
            passed=observed==t["expected"]
            evidence=json.dumps({"case":id,"actual":json.loads(observed),"expected":json.loads(t["expected"]),"passed":passed},sort_keys=True)
            digest=hashlib.sha256(evidence.encode()).hexdigest()
            run=c.execute("INSERT INTO runs(case_id,passed,evidence,digest) VALUES(?,?,?,?)",(id,passed,evidence,digest)).lastrowid
            if not passed: c.execute("INSERT INTO defects(run,status,resolution) VALUES(?,'open','')",(run,))
        return {"run":run,"passed":passed,"evidence":json.loads(evidence),"digest":digest}
    def resolve(self,id,resolution):
        if not isinstance(resolution,str) or not resolution.strip(): raise ValueError("Resolution required")
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            d=c.execute("SELECT d.*,r.case_id FROM defects d JOIN runs r ON r.id=d.run WHERE d.id=? AND d.status='open'",(id,)).fetchone()
            if not d: raise ValueError("Unknown open defect")
            latest=c.execute("SELECT * FROM runs WHERE case_id=? ORDER BY id DESC LIMIT 1",(d["case_id"],)).fetchone()
            if not latest["passed"] or latest["id"]<=d["run"]: raise ValueError("Passing retest required")
            c.execute("UPDATE defects SET status='closed',resolution=? WHERE id=?",(resolution,id))
        return {"closed":id}
    def qualification(self,phase,document):
        if phase not in ("IQ","OQ","PQ") or not isinstance(document,str) or not document.strip(): raise ValueError("Invalid qualification")
        with self.db() as c: c.execute("INSERT INTO qualifications VALUES(?,?) ON CONFLICT(phase) DO UPDATE SET document=excluded.document",(phase,document))
        return {"phase":phase}
    def report(self):
        with self.db() as c:
            req=[dict(x) for x in c.execute("SELECT * FROM requirements")]
            cases=[dict(x) for x in c.execute("SELECT c.*, (SELECT passed FROM runs WHERE case_id=c.id ORDER BY id DESC LIMIT 1) AS passed FROM cases c")]
            defects=[dict(x) for x in c.execute("SELECT * FROM defects")]
            qualifications=[dict(x) for x in c.execute("SELECT * FROM qualifications")]
            runs=[dict(x) for x in c.execute("SELECT * FROM runs")]
        matrix=[]
        for r in req:
            ids={r["id"]}|{x["id"] for x in req if x["parent"]==r["id"]}
            linked=[x for x in cases if x["req"] in ids]
            status="missing" if not linked else "failed" if any(x["passed"]==0 for x in linked) else "pending" if any(x["passed"] is None for x in linked) else "passed"
            matrix.append({**r,"risk":r["severity"]*r["likelihood"],"cases":[x["id"] for x in linked],"status":status})
        phases={p: any(x["phase"]==p for x in cases) and all(x["passed"]==1 for x in cases if x["phase"]==p) and any(x["phase"]==p for x in qualifications) for p in ("IQ","OQ","PQ")}
        ready=bool(matrix) and all(x["status"]=="passed" for x in matrix) and all(phases.values()) and not any(x["status"]=="open" for x in defects)
        return {"matrix":matrix,"cases":cases,"defects":defects,"qualifications":qualifications,"runs":runs,"phases":phases,"ready":ready}
