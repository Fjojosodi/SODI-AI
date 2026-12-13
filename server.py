import webtools
import os
import http.server, socketserver, json, os, ssl
import urllib.request, urllib.error, subprocess
PORT = 8080
BASE = os.path.dirname(os.path.abspath(__file__))
SB = os.path.join(BASE, 'sandbox')
os.makedirs(SB, exist_ok=True)
ALLOWED = set('ls cat pwd whoami uname df free uptime date'.split())
ALLOWED |= set('echo wc head tail grep find ip ps id'.split())
ALLOWED |= set('hostname du sort uniq cut tr'.split())
DENY = set('rm mv cp dd mkfs chmod chown sudo su curl'.split())
DENY |= set('wget ssh nc bash sh python3 perl kill reboot'.split())
DENY |= set('shutdown apt pip systemctl'.split())
BAD = set(';><&$`\\\n')
def stage_ok(s):
    p = s.split()
    if not p: return False
    b = os.path.basename(p[0])
    if b in DENY or b not in ALLOWED: return False
    return not any(c in BAD for c in s)
def run_tool(cmd):
    parts = [x.strip() for x in cmd.split('|')]
    if len(parts) > 4: return {'ok': False, 'out': 'حداکثر ۴ مرحله'}
    for p in parts:
        if not stage_ok(p): return {'ok': False, 'out': 'مجاز نیست: ' + p}
    out = b''
    try:
        for i, p in enumerate(parts):
            inp = out if i else None
            r = subprocess.run(p.split(), cwd=SB, input=inp,
                capture_output=True, timeout=8)
            out = r.stdout + r.stderr
        t = out.decode('utf-8', 'ignore')[:4000]
        return {'ok': True, 'out': t or '(خالی)'}
    except subprocess.TimeoutExpired:
        return {'ok': False, 'out': 'زمان تمام شد'}
    except Exception as e:
        return {'ok': False, 'out': str(e)}
def _post(url, payload, headers=None):
    ctx = ssl._create_unverified_context()
    req = urllib.request.Request(url,
        data=json.dumps(payload).encode(),
        headers=headers or {'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'})
    req.add_header('User-Agent','Mozilla/5.0')
    if '127.0.0.1' in url or 'localhost' in url:
        with urllib.request.urlopen(req, context=ctx, timeout=120) as r:
            return json.loads(r.read().decode())
    import socks
    host=req.host; path=req.selector
    sc=socks.socksocket()
    sc.set_proxy(socks.SOCKS5,'127.0.0.1',2090)
    sc.settimeout(120)
    sc.connect((host,443))
    ss=ctx.wrap_socket(sc,server_hostname=host)
    data=req.data or b''
    hdr='POST '+path+' HTTP/1.1\r\nHost: '+host+'\r\n'
    for k,v in req.headers.items(): hdr+=k+': '+v+'\r\n'
    hdr+='Content-Length: '+str(len(data))+'\r\nConnection: close\r\n\r\n'
    ss.sendall(hdr.encode()+data)
    buf=b''
    while True:
        c=ss.recv(65536)
        if not c: break
        buf+=c
    ss.close()
    head,body=buf.split(b'\r\n\r\n',1)
    if b'Transfer-Encoding: chunked' in head:
        out=b''
        while body:
            ln,body=body.split(b'\r\n',1)
            n=int(ln,16)
            if n==0: break
            out+=body[:n]; body=body[n+2:]
        body=out
    return json.loads(body.decode())

def _key(prov):
    fp = os.path.expanduser(chr(126)) + chr(47) + ".sodi" + chr(47) + prov + ".key"
    if os.path.exists(fp):
        return open(fp).read().strip()
    return ""

def chat(d):
    msg = d.get("message", "")
    prov = (d.get("provider") or "ollama").strip().lower()
    if prov not in ("groq","gemini","mistral","ollama","smart","ovh","llm7","web"): prov = "ollama"
    key = d.get("apiKey", "").strip() or _key(prov)
    sysp = d.get("system", "")
    base = ("نام تو سودی است (SODI)، دستیار شخصی فارسی‌زبان کاربر. هرگز خودت را ChatGPT یا OpenAI معرفی نکن؛ اگر پرسیدند بگو من سودی هستم. "
            "لحن: خودمانی و راحت مثل یک رفیق باحال، بدون تعارف و مقدمه. "
            "طول: پیش‌فرض ۱ تا ۳ جمله کوتاه. فقط اگر کاربر صریحاً توضیح مفصل خواست، بیشتر بنویس. "
            "هر دستور ترمینال یا کد را حتماً داخل بلوک کد جدا (سه بک‌تیک) بگذار تا راحت کپی شود. "
            "از فهرست‌های طولانی و تکرار سؤال پرهیز کن. محیط کاربر: Kali Linux؛ پروژه در /home/sodi/Projects/SODI-AI؛ سرویس وب sodi-web (پورت 8080)؛ VPN سرویس ss-local-sodi (shadowsocks، SOCKS5 روی 127.0.0.1:2090)؛ مغز آفلاین ollama با مدل qwen2.5:3b.")
    sysp = (sysp + chr(10) + base) if sysp else base
    sysp += chr(10) + "همیشه فقط و فقط به زبان فارسی پاسخ بده."
    hist = d.get("history", [])
    msgs = [{"role":"system","content":sysp}] + hist + [{"role":"user","content":msg}]
    if prov == "smart":
        import concurrent.futures as cf
        def _ask(pr):
            d2 = dict(d); d2["provider"]=pr
            return chat(d2)
        outs=[]
        with cf.ThreadPoolExecutor(max_workers=2) as ex:
            futs={ex.submit(_ask,pr):pr for pr in ("groq","gemini")}
            for f in cf.as_completed(futs):
                try: outs.append(f.result())
                except Exception: pass
        if len(outs)>=2:
            d3 = dict(d); d3["provider"]="groq"
            d3["message"]=("دو پاسخ زیر را در یک پاسخ فارسی کوتاه و روان ترکیب کن؛ تناقض‌ها را حل کن و بهترین را بده. فقط جواب نهایی.\n\nپاسخ ۱:\n"+outs[0]+"\n\nپاسخ ۲:\n"+outs[1])
            d3["history"]=[]
            try: return chat(d3)
            except Exception: pass
        if outs: return outs[0]
        d2 = dict(d); d2["provider"]="ollama"; d2["model"]=d.get("lmodel") or "qwen2.5:3b"
        return chat(d2)
    if prov == "ollama":
        model = d.get("model") or "qwen2.5:3b"
        p = {"model": model, "messages": msgs, "stream": False, "options": {"temperature": 0.3}}
        r = _post("http://127.0.0.1:11434/api/chat", p)
        return r["message"]["content"]
    if prov == "groq":
        model = d.get("model") or "openai/gpt-oss-120b"
        if not model: model = "openai/gpt-oss-120b"
        r = _post("https://api.groq.com/openai/v1/chat/completions",
            {"model": model, "messages": msgs, "temperature": 0.4, "max_tokens": 2048},
            {"Authorization": chr(66)+"earer "+key, "Content-Type":"application/json"})
        return r["choices"][0]["message"]["content"]
    if prov == "gemini":
        model = d.get("model") or "gemini-3.5-flash-lite"
        u = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent?key=" + key
        contents = [{"role":("model" if m["role"]=="assistant" else "user"), "parts":[{"text":m["content"]}]} for m in msgs if m["role"]!="system"]
        r = _post(u, {"contents": contents, "systemInstruction": {"parts":[{"text":sysp}]}, "generationConfig":{"temperature":0.4}})
        return r["candidates"][0]["content"]["parts"][0]["text"]
    if prov == "mistral":
        model = d.get("model") or "mistral-medium-latest"
        if not str(model).startswith("mistral"): model = "mistral-medium-latest"
        r = _post("https://api.mistral.ai/v1/chat/completions",
            {"model": model, "messages": msgs, "temperature":0.4},
            {"Authorization": chr(66)+"earer "+key, "Content-Type":"application/json"})
        return r["choices"][0]["message"]["content"]
    if prov == "ovh":
        model = d.get("model") or "Qwen3.5-9B"
        r = _post("https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions",
            {"model": model, "messages": msgs, "temperature": 0.4, "max_tokens": 2048},
            {"Content-Type":"application/json"})
        return r["choices"][0]["message"].get("content") or ""
    if prov == "llm7":
        model = d.get("model") or "gpt-oss:20b"
        r = _post("https://api.llm7.io/v1/chat/completions",
            {"model": model, "messages": msgs, "temperature": 0.4, "max_tokens": 2048},
            {"Content-Type":"application/json"})
        return r["choices"][0]["message"].get("content") or ""
    if prov == "web":
        q = d.get("message","")
        hits = webtools.search(q, 4)
        ctx = ["نتایج جست‌وجو:\n" + "\n".join("- "+t+" | "+u for t,u in hits)]
        for t,u in hits[:3]:
            try:
                body = webtools.fetch(u, 3000)
                if len(body) > 200: ctx.append("["+t+"]("+u+")\n"+body)
            except Exception: pass
        if not ctx: return "جست‌وجو نتیجه‌ای نداد."
        sysmsg = base + "\n\nاز متن زیر برای پاسخ استفاده کن و منبع را در آخر بیاور:\n\n" + "\n\n".join(ctx)
        m2 = [{"role":"system","content":sysmsg}] + msgs[-4:]
        try:
            r = _post("https://api.groq.com/openai/v1/chat/completions",
                {"model":"openai/gpt-oss-120b","messages":m2,"temperature":0.3,"max_tokens":1500},
                {"Content-Type":"application/json","Authorization":"Bearer "+_key("groq")})
            return r["choices"][0]["message"].get("content") or ""
        except Exception:
            r = _post("https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions",
                {"model":"Qwen3.5-9B","messages":m2,"temperature":0.3,"max_tokens":1500},
                {"Content-Type":"application/json"})
            return r["choices"][0]["message"].get("content") or ""
    raise Exception("provider not handled: "+prov)

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def _js(self, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()
    def do_GET(self):
        if '?' in self.path: self.path = self.path.split('?')[0]
        if self.path == '/': self.path = '/web/index.html'
        if self.path == '/hub': self.path = '/web/hub.html'
        return super().do_GET()
    def do_POST(self):
        try:
            n = int(self.headers.get('Content-Length', 0))
            d = json.loads(self.rfile.read(n) or b'{}')
            if self.path == '/api/chat':
                return self._js({'reply': chat(d)})
            if self.path == '/tool':
                return self._js(run_tool(d.get('cmd', '')))
            self._js({'error': 'not found'})
        except Exception as e:
            self._js({'error': str(e)})


_orig_chat = chat
def chat(d):
    try:
        return _orig_chat(d)
    except Exception as e1:
        if (d.get('provider') or 'ollama') != 'ollama':
            d2 = dict(d); d2['provider']='ollama'; d2['model']='qwen2.5:3b'
            try:
                return _orig_chat(d2)
            except Exception:
                pass
        raise

os.chdir(BASE)
socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(('127.0.0.1', PORT), H) as s:
    print('SODI ready on', PORT)
    s.serve_forever()
