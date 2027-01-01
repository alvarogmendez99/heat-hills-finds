import re,time,json,urllib.error,buscar
from comprobar import leer
def p(*a): print(*a,flush=True)
def ve(u,n):
    time.sleep(2.5)
    if not n.deja(u): p(u,"ROBOTS NO"); return ""
    try: c,f,h=leer(u,4_000_000); p(u,c,f,len(h)); return h
    except Exception as x: p(u,str(x)[:80]); return ""
g=buscar.Normas("www.motorcyclenews.com")
for u in ("https://www.motorcyclenews.com/bikes-for-sale/search-results/?make=Ducati","https://www.motorcyclenews.com/bikes-for-sale/ducati/?page=2","https://www.motorcyclenews.com/bikes-for-sale/search-results/?make=Ducati&page=2","https://www.motorcyclenews.com/bikes-for-sale/classic/"):
    h=ve(u,g); L=list(dict.fromkeys(re.findall(r'href="(/bikes-for-sale/[a-z0-9-]+/[^"/]+/[0-9a-f-]{30,}/)"',h))); p("  fichas",len(L),L[:3]); p("  paginas",list(dict.fromkeys(re.findall(r'href="([^"]*page=[^"]*)"',h)))[:5]); p("  total",re.findall(r"([\d,]+)\s*(?:<!-- -->)?\s*(?:bikes|results|motorbikes)",h)[:5])
i=h.find('"price'); p(h[max(0,i-1500):i+600] if i>0 else "sin json")
g=buscar.Normas("www.gumtree.com"); p([ (a,x.pattern) for _,a,x in g.r if "page" in x.pattern or "motor" in x.pattern][:20])
for m in ("ducati","bmw","triumph","aprilia","ktm"):
    h=ve(f"https://www.gumtree.com/motorbikes-scooters/uk/{m}",g); a=re.findall(r"<article.*?</article>",h,re.S); p(m,len(a))
    if a and m=="ducati": p(re.sub(r"<style.*?</style>","",a[1],flags=re.S)[:2500])
h=ve("https://www.gumtree.com/motorbikes-scooters/uk/ducati/page2",g)
g=buscar.Normas("motos.coches.net")
for u in ("https://motos.coches.net/segunda-mano/ducati/","https://motos.coches.net/segunda-mano/ducati/monster/","https://motos.coches.net/segunda-mano/ducati/?pg=2"):
    h=ve(u,g); a=re.findall(r'href="(/ocasion/[^"]+)"',h); p(len(set(a)),re.findall(r"([\d.]+) (?:motos|anuncios|resultados)",h)[:3]); k=h.find("__INITIAL_PROPS__"); p("json",k,h[k:k+200] if k>0 else "")
    j=h.find("mt-CardAd-attr"); 
i=h.find("segunda-mano/ducati/"); p([x for x in dict.fromkeys(re.findall(r'"?(/segunda-mano/ducati/[a-z0-9-]+/?)',h))][:40])
m=re.search(r'window\.__INITIAL_PROPS__ = JSON\.parse\("(.*?)"\);',h,re.S)
if m:
    d=json.loads(json.loads('"'+m[1]+'"')); q=json.dumps(d); k=q.find('"price"'); p(q[max(0,k-900):k+900])
