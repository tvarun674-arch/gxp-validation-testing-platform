import unittest,tempfile,os,hashlib,threading,json,urllib.request
from http.server import ThreadingHTTPServer
from validation import Validation
from app import handler
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.v=Validation(os.path.join(self.tmp.name,"db"))
        self.v.requirement("U","URS","Document control",5,3)
        self.v.requirement("F","FRS","Approval",4,2,"U")
    def tearDown(self): self.tmp.cleanup()
    def test_lifecycle(self):
        for p in ("IQ","OQ","PQ"):
            self.v.case(p,"F",p,200,200)
            self.v.qualification(p,"Synthetic evidence")
            self.assertTrue(self.v.execute(p)["passed"])
        self.assertTrue(self.v.report()["ready"])
        self.assertTrue(Validation(self.v.path).report()["ready"])
    def test_defect(self):
        self.v.case("T","F","OQ",400,200)
        self.assertFalse(self.v.execute("T")["passed"])
        with self.assertRaises(ValueError): self.v.resolve(1,"fixed")
        self.v.execute("T",200)
        self.v.resolve(1,"Retested")
        self.assertEqual(self.v.report()["defects"][0]["status"],"closed")
        for r in self.v.report()["runs"]:
            self.assertEqual(hashlib.sha256(r["evidence"].encode()).hexdigest(),r["digest"])
    def test_requirements(self):
        with self.assertRaises(ValueError): self.v.requirement("X","FRS","Invalid",1,1,"missing")
        self.assertEqual(self.v.report()["matrix"][0]["risk"],15)
        self.assertFalse(self.v.report()["ready"])
    def test_http(self):
        s=ThreadingHTTPServer(("127.0.0.1",0),handler(self.v))
        t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        base="http://127.0.0.1:"+str(s.server_port)
        def call(p,d=None):
            req=urllib.request.Request(base+p,data=None if d is None else json.dumps(d).encode(),headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req,timeout=3) as r: return r.status,r.read()
        try:
            self.assertEqual(call("/")[0],200)
            self.assertEqual(call("/cases",{"id":"T","req":"F","phase":"IQ","actual":1,"expected":1})[0],200)
            self.assertTrue(json.loads(call("/execute",{"id":"T"})[1])["passed"])
            self.assertEqual(len(json.loads(call("/report")[1])["runs"]),1)
        finally: s.shutdown();s.server_close();t.join()
