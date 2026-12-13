import re, html, urllib.parse, requests
PROXY={"http":"socks5h://127.0.0.1:2090","https":"socks5h://127.0.0.1:2090"}
UA={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
def get(url, **kw):
    return requests.get(url, headers=UA, proxies=PROXY, timeout=25, **kw)
def search(q, n=5):
    r=get("https://html.duckduckgo.com/html/", params={"q":q})
    out=[]
    for m in re.finditer(r'result__a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S):
        href=html.unescape(m.group(1))
        if "uddg=" in href:
            href=urllib.parse.unquote(href.split("uddg=")[1].split("&")[0])
        title=re.sub(r"<[^>]+>","",m.group(2))
        out.append((html.unescape(title).strip(), href))
        if len(out)>=n: break
    return out
def fetch(url, limit=6000):
    try:
        r=get(url)
    except Exception:
        r=requests.get(url, headers=UA, proxies=PROXY, timeout=25, verify=False)
    t=re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>"," ",r.text)
    t=re.sub(r"(?s)<[^>]+>"," ",t)
    t=html.unescape(t)
    t=re.sub(r"\s+"," ",t).strip()
    return t[:limit]
