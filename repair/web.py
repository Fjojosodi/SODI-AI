import os,sys,json,threading
from http.server import HTTPServer,BaseHTTPRequestHandler
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import doctor

PAGE=os.path.join(os.path.dirname(os.path.abspath(__file__)),"index.html")

def run_checks(fix=False):
    doctor.R.clear();doctor.FX.clear()
    doctor.FIX=fix
    for fn in (doctor.c_svc,doctor.c_port,doctor.c_keys,doctor.c_oll,
               doctor.c_dns,doctor.c_prx,doctor.c_dsk,doctor.c_net,doctor.c_log):
        try:fn()
        except Exception as e:doctor.wn(fn.__name__,"خطای داخلی: "+str(e))
    out=[]
    for r in doctor.R:
        out.append({"level":r[0],"title":r[1],"detail":r[2],
                    "fixable":r[3] if len(r)>3 else False})
    return {"results":out,"fixes":list(doctor.FX)}

class H(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def _send(self,code,body,ctype="application/json; charset=utf-8"):
        b=body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Content-Type")
        self.end_headers()
        self.wfile.write(b)
    def do_OPTIONS(self):
        self._send(204,"")
    def do_GET(self):
        if self.path.startswith("/api/check"):
            self._send(200,json.dumps(run_checks(False),ensure_ascii=False));return
        try:
            with open(PAGE,encoding="utf-8") as f:self._send(200,f.read(),"text/html; charset=utf-8")
        except Exception:self._send(404,"not found","text/plain")
    def do_POST(self):
        if self.path.startswith("/api/fix"):
            self._send(200,json.dumps(run_checks(True),ensure_ascii=False));return
        self._send(404,"not found","text/plain")

if __name__=="__main__":
    port=int(os.environ.get("PORT","8090"))
    print("repair shop on 0.0.0.0:%d"%port,flush=True)
    HTTPServer(("0.0.0.0",port),H).serve_forever()
