import re,json,html,collections,buscar,motos as m
def p(*a): print(*a,flush=True)
g=buscar.Normas("www.gumtree.com")
for q in ("bmw-r1200gs","triumph-bonneville","aprilia-tuono","ktm-690"):
    h=m.pagina(f"https://www.gumtree.com/motorbikes-scooters/uk/{q}",g); a=re.findall(r"<article.*?</article>",h,re.S); p(q,len(h),len(a),collections.Counter(re.findall(r'href="(/p/[^"/]+)',h)).most_common(4))
    i=h.find(a[1]) if len(a)>1 else 0; p("  previo",re.findall(r'href="([^"]+)"',h[i-2500:i])[-2:]); p("  ",[re.sub(r"<[^>]+>","|",re.sub(r"<(style|svg).*?</\1>","",x,flags=re.S))[:300] for x in a[:2]])
g=buscar.Normas("motos.coches.net")
h=m.pagina("https://motos.coches.net/segunda-mano/ducati/monster/",g); i=h.find("window.__staticRouterHydrationData"); x=re.search(r'JSON\.parse\((".*?")\);?\s*$',h[i:h.find("</script>",i)],re.S); d=json.loads(json.loads(x[1]))
def busca(o,r=""):
    if isinstance(o,dict):
        for k,v in o.items(): busca(v,r+"."+k)
    elif isinstance(o,list):
        if len(o)>=5 and isinstance(o[0],dict) and len(o[0])>6: p(r,len(o),json.dumps(o[1],ensure_ascii=False)[:1500])
        for v in o[:2]: busca(v,r+"[]")
busca(d); l=list(m.nudos(d)); p("nudos",len(l))
