import re,time,json,html,urllib.request,buscar
from comprobar import leer,AGENTE
def p(*a): print(*a,flush=True)
def ve(u,n):
    time.sleep(2.5)
    if not n.deja(u): p(u,"ROBOTS NO"); return ""
    try: c,f,h=leer(u,5_000_000); p(u,c,f,len(h)); return h
    except Exception as x: p(u,str(x)[:80]); return ""
lim=lambda s: re.sub(r"\s+"," ",re.sub(r"<(style|svg|script).*?</\1>","",s,flags=re.S))
g=buscar.Normas("www.gumtree.com")
for q in ("ducati-916","ducati-monster","bmw-r80","triumph-speed-triple","aprilia-rsv-mille"):
    h=ve(f"https://www.gumtree.com/motorbikes-scooters/uk/{q}",g); a=re.findall(r"<article.*?</article>",h,re.S); p(q,len(a),[html.unescape(x)[:60] for x in re.findall(r'data-q="tile-title"[^>]*>([^<]*)',h)][:30])
    if q=="ducati-916" and a: p(re.sub(r' (class|data-testid|aria-hidden|style)="[^"]*"',"",lim(a[2]))[:2500]); im=re.findall(r'src="(https://img.gumtree.com/[^"]+)"',h)[:2]
    if q=="ducati-916": p("antes del article",re.sub(r' class="[^"]*"',"",lim(h[h.find("<article")-700:h.find("<article")])))
for s in ("86","79","1","0","75","80","84"):
    try:
        r=urllib.request.urlopen(urllib.request.Request(re.sub(r"/\d+$","/"+s,im[0]),headers={"User-Agent":AGENTE}),timeout=20); b=r.read(); p("img",s,r.status,len(b),r.headers.get("content-type"))
    except Exception as x: p("img",s,str(x)[:60])
g=buscar.Normas("www.motorcyclenews.com")
for u in ("ducati/916","ducati/monster","bmw/r80","triumph/speed-triple"):
    h=ve(f"https://www.motorcyclenews.com/bikes-for-sale/{u}/",g); p(len(set(re.findall(r'href="(/bikes-for-sale/[a-z0-9-]+/[^"/]+/[0-9a-f-]{30,}/)"',h))))
g=buscar.Normas("motos.coches.net")
for u in ("ducati/monster","ducati/916","ducati/748","bmw/r-80","triumph/speed-triple"):
    h=ve(f"https://motos.coches.net/segunda-mano/{u}/",g)
    p("€",len(re.findall("€",h)),"cards",h.count('mt-CardAd-attr"'),"ocasion",len(set(re.findall(r'/ocasion/[^"\\]+',h))),"total",re.findall(r"<h1[^>]*>(.*?)</h1>",h,re.S)[:1])
    if u=="ducati/monster":
        i=h.find("mt-CardAd-attr"); p(re.sub(r' (class|data-testid|aria-hidden|style|role)="[^"]*"',"",lim(h[i-4500:i+900]))[:2600])
        for s in re.findall(r"<script[^>]*>(.*?)</script>",h,re.S):
            if "year" in s and len(s)>20000: p("SCRIPT",len(s),s[:200]); k=s.find("year"); p(s[max(0,k-1500):k+700]); break
A="https://www.autoscout24.de"; N=buscar.Normas("www.autoscout24.de")
for m in ("ducati","bmw","triumph","aprilia","ktm"):
    d=buscar.datos(f"{A}/lst-moto/{m}?atype=B&cy=E",N); p(m,"ES",d.get("numberOfResults")); d=buscar.datos(f"{A}/lst-moto/{m}?atype=B&cy=D%2CI%2CF%2CE%2CB%2CNL%2CA",N); p(m,"UE",d.get("numberOfResults"))
