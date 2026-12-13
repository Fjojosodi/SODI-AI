import os,re,sys,json,socket,shutil,subprocess
H=os.path.expanduser("~")
SVC="sodi-web";PORT=8080;OP=11434;OM="qwen2.5:3b"
FIX="--fix" in sys.argv
R=[];FX=[]
def ok(t,d=""):R.append(("ok",t,d))
def bad(t,d="",f=False):R.append(("bad",t,d,f))
def wn(t,d=""):R.append(("warn",t,d))
def run(c,t=8):
 try:
  p=subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t)
  return p.returncode,(p.stdout or "").strip(),(p.stderr or "").strip()
 except subprocess.TimeoutExpired:return 124,"","timeout"
 except Exception as e:return 1,"",str(e)
def sd(c,t=20):
 rc,o,e=run("sudo -n "+c,t)
 if rc==0:return True,o
 if sys.stdin.isatty():
  rc2,o2,e2=run("sudo "+c,t);return rc2==0,(o2 or e2)
 return False,e
def po(p,h="127.0.0.1"):
 s=socket.socket();s.settimeout(1.5)
 try:return s.connect_ex((h,p))==0
 finally:s.close()
def anyp(p):
 rc,o,_=run("ss -tlnH 2>/dev/null | grep -c ':%d '"%p)
 try:return int(o)>0
 except:return False
def c_svc():
 rc,o,_=run("systemctl is-active "+SVC)
 if o=="active":ok("سرویس SODI AI","فعال است")
 else:
  bad("سرویس SODI AI","وضعیت: "+(o or "نامشخص"),True)
  if FIX:
   g,m=sd("systemctl restart "+SVC)
   FX.append("سرویس ری‌استارت شد" if g else "ری‌استارت ناموفق: "+m[:60])
def c_port():
 if anyp(PORT):ok("پورت %d"%PORT,"گوش می‌دهد")
 else:bad("پورت %d"%PORT,"بسته است",True)
def c_keys():
 f=[];m=[]
 for k in ["groq","gemini","mistral"]:
  p=os.path.join(H,".sodi",k+".key")
  (f if os.path.isfile(p) and os.path.getsize(p)>10 else m).append(k)
 if f:ok("کلیدهای API","موجود: "+", ".join(f))
 if m:wn("کلیدهای API","نبود: "+", ".join(m))
def c_oll():
 if po(OP):
  rc,o,_=run("ollama list 2>/dev/null")
  if OM.split(":")[0] in o:ok("Ollama",OM+" آماده")
  else:wn("Ollama","مدل "+OM+" نیست")
 else:
  bad("Ollama","اجرا نمی‌شود",True)
  if FIX:
   run("nohup ollama serve >/dev/null 2>&1 &",3);FX.append("Ollama اجرا شد")
def c_dns():
 rc,o,_=run("getent ahostsv4 example.com | head -1")
 if o:ok("DNS / IPv4","درست است");return
 bad("DNS / IPv4","فقط IPv6 می‌دهد (apt و مرورگر هنگ می‌کنند)",True)
 if FIX:
  g,m=sd("sh -c 'cp /etc/resolv.conf /etc/resolv.conf.bak 2>/dev/null; printf \"nameserver 8.8.8.8\\nnameserver 1.1.1.1\\n\" > /etc/resolv.conf'")
  FX.append("DNS اصلاح شد" if g else "DNS ناموفق: "+m[:60])
def c_prx():
 env={k:v for k,v in os.environ.items() if "proxy" in k.lower()}
 dead=[]
 for k,v in env.items():
  m=re.search(r"127\.0\.0\.1:(\d+)",v)
  if m and not po(int(m.group(1))):dead.append(k+"="+v)
 rc,mode,_=run("gsettings get org.gnome.system.proxy mode 2>/dev/null")
 gd=False
 if mode.strip().strip("'")=="manual":
  rc,h,_=run("gsettings get org.gnome.system.proxy.http host 2>/dev/null")
  rc,p,_=run("gsettings get org.gnome.system.proxy.http port 2>/dev/null")
  try:
   if not po(int(p.strip())):gd=True
  except:pass
 if dead or gd:
  d="پروکسی مرده"
  if gd:d+=" — GNOME روی پورت خالی"
  bad("پروکسی",d,True)
  if FIX:
   if gd:
    run("gsettings set org.gnome.system.proxy mode 'none'");FX.append("پروکسی GNOME خاموش شد")
   if dead:FX.append("متغیرهای پروکسی شل را unset کنید")
 else:ok("پروکسی","مشکلی نیست")
def c_dsk():
 for p,l in [("/","ریشه /"),("/mnt/data","داده /mnt/data")]:
  if not os.path.isdir(p):continue
  try:
   t,u,f=shutil.disk_usage(p);pc=u/t*100;gb=f/1024**3
   if pc>92:bad("دیسک "+l,"%.1fGB آزاد (%.0f%% پر)"%(gb,pc))
   elif pc>80:wn("دیسک "+l,"%.1fGB آزاد (%.0f%% پر)"%(gb,pc))
   else:ok("دیسک "+l,"%.1fGB آزاد"%gb)
  except Exception as e:wn("دیسک "+l,str(e))
def c_net():
 for n,h in [("Groq","api.groq.com"),("Gemini","generativelanguage.googleapis.com")]:
  rc,o,_=run("timeout 6 curl -4 -s -o /dev/null -w '%{http_code}' https://"+h+"/")
  if o=="200" or o=="401" or o=="400":ok("دسترسی "+n,"کد "+o)
  elif o=="403":wn("دسترسی "+n,"بلاک شده (403) — VPN را وصل کنید")
  else:wn("دسترسی "+n,"بدون پاسخ (VPN را چک کنید)")
def c_log():
 rc,o,_=run("journalctl -u "+SVC+" -n 40 --no-pager 2>/dev/null")
 e=[l for l in o.splitlines() if re.search(r"(ERROR|Traceback|Exception|CRITICAL)",l)]
 if e:bad("لاگ سرویس","%d خط خطا — %s"%(len(e),e[-1][:90]))
 else:ok("لاگ سرویس","خطایی نیست")
def main():
 print("🔧 تعمیرگاه سودی\nدر حال بررسی...\n")
 for fn in (c_svc,c_port,c_keys,c_oll,c_dns,c_prx,c_dsk,c_net,c_log):
  try:fn()
  except Exception as e:wn(fn.__name__,"خطای داخلی: "+str(e))
 ic={"ok":"✔","bad":"✘","warn":"!"}
 for r in R:
  lv,t,d=r[0],r[1],r[2];fx=r[3] if len(r)>3 else False
  ln=" %s %s"%(ic[lv],t)
  if d:ln+=" — "+d
  if fx and not FIX:ln+="  (قابل تعمیر)"
  print(ln)
 nb=sum(1 for r in R if r[0]=="bad")
 nw=sum(1 for r in R if r[0]=="warn")
 print()
 if FX:
  print("تعمیرات انجام‌شده:")
  for f in FX:print("  • "+f)
  print()
 if nb==0 and nw==0:print("همه‌چیز سالم است ✅")
 elif nb==0:print("%d هشدار (بدون خطای جدی)"%nw)
 else:print("%d مشکل و %d هشدار پیدا شد."%(nb,nw)+("" if FIX else " برای تعمیر: python3 doctor.py --fix"))
 return 0 if nb==0 else 1
if __name__=="__main__":sys.exit(main())
