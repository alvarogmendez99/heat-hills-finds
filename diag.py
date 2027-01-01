import re,html,time,buscar,motos as m
def p(*a): print(*a,flush=True)
def serie(n,us,cuenta):
    mal=0
    for i,u in enumerate(us):
        t=time.time()
        try: h=m.pagina(u,n)
        except Exception as e: p(i,u[-40:],type(e).__name__,getattr(e,"code","")); mal+=1
        else:
            c=len(re.findall(cuenta,h)); p(i,u[-40:],len(h),c,round(time.time()-t,1),"" if c else html.unescape((re.search(r"<title[^>]*>(.*?)</title>",h,re.S) or [0,"-"])[1])[:80]+" | "+re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",re.sub(r"<(script|style).*?</\1>","",h,flags=re.S)))[:200]); mal=0 if c else mal+1
        if mal>=3: p("paro"); return
serie(buscar.Normas("motos.coches.net"),[f"https://motos.coches.net/segunda-mano/{s}/" for s in m.ESP[:16]],r'/ocasion/')
serie(buscar.Normas("www.gumtree.com"),[f"https://www.gumtree.com/motorbikes-scooters/uk/{q}" for q in m.BUSCAR],r"<article")
