import os,json,sqlite3
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from validation import Validation
def handler(v):
    class Handler(BaseHTTPRequestHandler):
        def reply(self,status,data,kind="application/json"):
            self.send_response(status);self.send_header("Content-Type",kind);self.end_headers()
            self.wfile.write((json.dumps(data) if kind=="application/json" else data).encode())
        def do_GET(self):
            if self.path=="/": return self.reply(200,PAGE,"text/html; charset=utf-8")
            if self.path=="/report": return self.reply(200,v.report())
            self.reply(404,{"error":"Unknown endpoint"})
        def do_POST(self):
            routes={"/requirements":v.requirement,"/cases":v.case,"/execute":v.execute,"/defects/resolve":v.resolve,"/qualifications":v.qualification}
            try:
                if self.path not in routes: return self.reply(404,{"error":"Unknown endpoint"})
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=1000000: raise ValueError("Invalid request size")
                d=json.loads(self.rfile.read(size))
                self.reply(200,routes[self.path](**d))
            except (ValueError,TypeError,KeyError,sqlite3.IntegrityError) as e: self.reply(400,{"error":str(e)})
    return Handler
PAGE="""<!doctype html><meta charset=utf-8><title>GxP Validation</title><style>body{font:15px system-ui;background:#eef2f7;color:#18334c;max-width:1100px;margin:30px auto;padding:20px}section{background:white;padding:20px;margin:15px 0;border-radius:9px}textarea{width:95%;height:120px}button,select{padding:10px;margin:6px}button{background:#176b78;color:white;border:0}td,th{padding:9px;border-bottom:1px solid #ddd;text-align:left}table{width:100%}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>GxP Validation Workspace</h1><p>Educational prototype — synthetic evidence only</p><section><h2>Validation readiness</h2><p id=summary></p><button onclick="load()">Refresh</button><button onclick="download()">Export JSON report</button><table><thead><tr><th>Requirement</th><th>Type</th><th>Risk</th><th>Cases</th><th>Status</th></tr></thead><tbody id=rows></tbody></table></section><section><h2>Validation operations</h2><select id=op><option value="/requirements">URS / FRS</option><option value="/cases">Test case</option><option value="/execute">Execute comparison</option><option value="/defects/resolve">Close defect</option><option value="/qualifications">IQ / OQ / PQ document</option></select><textarea id=data></textarea><button onclick="submitOp()">Execute operation</button><pre id=out></pre></section><section><h2>Evidence and defects</h2><pre id=evidence></pre></section><script>const el=x=>document.getElementById(x);const samples={'/requirements':{id:'URS-1',kind:'URS',description:'Document control',severity:5,likelihood:3},'/cases':{id:'TC-1',req:'URS-1',phase:'OQ',actual:200,expected:200},'/execute':{id:'TC-1'},'/defects/resolve':{id:1,resolution:'Corrected and retested'},'/qualifications':{phase:'OQ',document:'Synthetic qualification evidence'}};function sample(){el('data').value=JSON.stringify(samples[el('op').value],null,2)}el('op').onchange=sample;sample();let report;async function api(p,d){const r=await fetch(p,d===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});const j=await r.json();if(!r.ok)throw Error(JSON.stringify(j));return j}async function load(){try{report=await api('/report');el('summary').textContent=(report.ready?'Ready':'Not ready')+' | '+JSON.stringify(report.phases);el('rows').replaceChildren();for(const r of report.matrix){const tr=document.createElement('tr');for(const x of [r.id,r.kind,r.risk,r.cases.join(', '),r.status]){const td=document.createElement('td');td.textContent=x;tr.append(td)}el('rows').append(tr)}el('evidence').textContent=JSON.stringify({runs:report.runs,defects:report.defects,qualifications:report.qualifications},null,2)}catch(e){el('out').textContent=e.message}}async function submitOp(){try{el('out').textContent=JSON.stringify(await api(el('op').value,JSON.parse(el('data').value)),null,2);await load()}catch(e){el('out').textContent=e.message}}function download(){if(!report)return;const u=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='validation-report.json';a.click();URL.revokeObjectURL(u)}load()</script>"""
if __name__=="__main__":
    ThreadingHTTPServer((os.environ.get("HOST","127.0.0.1"),int(os.environ.get("PORT","8000"))),handler(Validation(os.environ.get("APP_DB","validation.db")))).serve_forever()
