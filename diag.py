import json,re,time,urllib.error
import buscar
from comprobar import leer
def p(*a): print(*a,flush=True)
A="https://www.autoscout24.de"; N=buscar.Normas("www.autoscout24.de"); EU="cy=A%2CB%2CD%2CF%2CI%2CL%2CNL"
def forma(o,n=0,k=""):
    if n>4: return
    if isinstance(o,dict):
        for a,b in list(o.items())[:70]:
            if isinstance(b,(dict,list)): p("  "*n+a+":",type(b).__name__,len(b)); forma(b,n+1)
            else: p("  "*n+a+"=",str(b)[:160].replace("\n"," "))
    elif isinstance(o,list) and o: forma(o[0],n+1) if isinstance(o[0],(dict,list)) else p("  "*n,str(o[:6])[:200])
M="volkswagen bmw mercedes-benz audi ford opel renault peugeot citroen seat skoda toyota fiat hyundai kia nissan mazda volvo mini honda mitsubishi suzuki dacia alfa-romeo jaguar land-rover porsche lexus smart subaru jeep cupra ds-automobiles abarth chevrolet saab lancia infiniti lotus chrysler dodge daihatsu ssangyong mg".split()
for m in M:
    try:
        e=buscar.datos(f"{A}/lst/{m}?atype=C&{EU}&ustate=N%2CU&pricefrom=1500&priceto=25000&adage=1&sort=age&desc=1",N); s=buscar.datos(f"{A}/lst/{m}?atype=C&cy=E&ustate=N%2CU&fregfrom=2003&priceto=45000",N); p(m,e.get("numberOfResults"),s.get("numberOfResults"))
    except Exception as x: p(m,type(x).__name__,str(x)[:80])
for q in ("damaged_listing=exclude","","damaged_listing=include","ustate=A","ustate=A%2CN%2CU","damaged_listing=damaged"):
    d=buscar.datos(f"{A}/lst/volkswagen?atype=C&{EU}&adage=1&sort=age&desc=1&priceto=25000&{q}",N); p("avería",q,d.get("numberOfResults"),[x["vehicle"].get("isCurrentlyDamaged") for x in d["listings"]].count(True), [x["vehicle"].get("offerType") for x in d["listings"]][:5])
    if x0:=next((x for x in d["listings"] if x["vehicle"].get("isCurrentlyDamaged")),None): malo=x0
d=buscar.datos(f"{A}/lst/volkswagen?atype=C&{EU}&adage=1&eq=48",N); p("derecha",d.get("numberOfResults"))
u=A+d["listings"][0]["url"] if d["listings"] else None
d=buscar.datos(f"{A}/lst/opel?atype=C&{EU}&adage=1&sort=price&pricefrom=2000",N); u=A+d["listings"][0]["url"]
p(u,N.deja(u))
try: forma(buscar.datos(u,N).get("listingDetails") or {})
except Exception as x: p("ficha",type(x).__name__,str(x)[:200])
p("=== gumtree"); g=buscar.Normas("www.gumtree.com"); u="https://www.gumtree.com/cars-vans-motorbikes/motorbikes-scooters/uk/srpsearch+ducati-ducati"; p(g.deja(u),g.deja(u+"/page2"))
h=leer("https://www.gumtree.com/motorbikes-scooters/uk/ducati",3_000_000)[2]; i=h.find("£",h.find("<article")); p(re.sub(r"\s+"," ",h[h.find("<article"):][:2600])); p(json.dumps(re.findall(r'href="(/p/[^"]+)"',h)[:6])); 
p((re.search(r'application/ld\+json"[^>]*>(.*?)</script>',h,re.S) or [0,""])[1][:1200])
p("=== mcn"); g=buscar.Normas("www.motorcyclenews.com"); p([ (a,x.pattern) for _,a,x in g.r][:40])
h=leer("https://www.motorcyclenews.com/bikes-for-sale/",3_000_000)[2]; L=list(dict.fromkeys(re.findall(r'href="([^"]*bikes-for-sale/[^"]*)"',h))); p([l for l in L if "_next" not in l][:40])
for u in ("https://www.motorcyclenews.com/bikes-for-sale/ducati/","https://www.motorcyclenews.com/bikes-for-sale/used/ducati/","https://www.motorcyclenews.com/bikes-for-sale/search/?make=ducati"):
    time.sleep(2.5)
    try: c,f,h=leer(u,3_000_000); p(u,g.deja(u),c,f,len(h),len(re.findall("£",h))); i=h.find("£"); p(re.sub(r"\s+"," ",h[max(0,i-900):i+500]))
    except Exception as x: p(u,g.deja(u),str(x)[:80])
p("=== motos.net"); g=buscar.Normas("motos.coches.net"); p([ (a,x.pattern) for _,a,x in g.r][:60])
for u in ("https://motos.coches.net/segunda-mano/ducati/","https://motos.coches.net/ducati/segunda-mano/","https://motos.coches.net/segunda-mano/"):
    time.sleep(2.5)
    try: c,f,h=leer(u,3_000_000); p(u,g.deja(u),c,f,len(h),len(re.findall("€",h))); i=h.find("€"); p(re.sub(r"\s+"," ",h[max(0,i-700):i+300])); p(re.findall(r'href="([^"]*ducati[^"]*)"',h)[:12])
    except Exception as x: p(u,g.deja(u),str(x)[:80])
