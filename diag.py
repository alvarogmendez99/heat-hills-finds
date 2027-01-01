import json,re,time,urllib.error
import buscar
from comprobar import leer
def p(*a): print(*a,flush=True)
A="https://www.autoscout24.de"; N=buscar.Normas("www.autoscout24.de")
EU="cy=A%2CB%2CD%2CF%2CI%2CL%2CNL"
urls={"marca-nuevos":A+"/lst/volkswagen?atype=C&"+EU+"&sort=age&desc=1&ustate=N%2CU&pricefrom=1500&priceto=25000","marca-ayer":A+"/lst/volkswagen?atype=C&"+EU+"&sort=age&desc=1&ustate=N%2CU&pricefrom=1500&priceto=25000&adage=1",
"marca-es":A+"/lst/volkswagen?atype=C&cy=E&sort=age&desc=1&ustate=N%2CU&fregfrom=2012&fregto=2012","averiados":A+"/lst/volkswagen?atype=C&"+EU+"&sort=age&desc=1&ustate=N%2CU&damaged_listing=only","todo":A+"/lst?atype=C&"+EU+"&sort=age&desc=1","particular":A+"/lst/volkswagen?atype=C&"+EU+"&custtype=P&sort=age&desc=1",
"motos-es":A+"/lst-moto/ducati?atype=B&cy=E&sort=age&desc=1","motos-es2":A+"/lst/ducati?atype=B&cy=E"}
for k,u in urls.items():
    try:
        if not N.deja(u): p(k,"ROBOTS NO"); continue
        d=buscar.datos(u,N); l=d.get("listings") or []
        p(k,"resultados",d.get("numberOfResults"),"paginas",d.get("numberOfPages"),"leidos",len(l))
        if l and k in("marca-nuevos","averiados","motos-es"): x=dict(l[0]); x["images"]=len(x.get("images") or []); p(json.dumps(x,ensure_ascii=False)[:3500]); p("claves pagina",list(d)[:60])
        if l: p([ (x["vehicle"].get("make"),x["vehicle"].get("model"),x.get("tracking",{}).get("price")) for x in l[:6]])
    except Exception as e: p(k,type(e).__name__,str(e)[:150])
for host,rutas in {"www.carandclassic.com":["/list/3/ducati/","/search?vehicle_type=bikes&make=ducati","/list/bikes/ducati"],"www.gumtree.com":["/motorbikes-scooters/uk/ducati","/search?search_category=motorbikes-scooters&q=ducati"],"www.motorcyclenews.com":["/bikes-for-sale/"],"bikesforsale.motorcyclenews.com":["/","/ducati"],"www.pistonheads.com":["/buy/search?category=used-bikes","/buy/bikes"],"www.bikesales.co.uk":["/"],"www.autotrader.co.uk":["/bikes"],"www.thebikemarket.co.uk":["/bikes/"],"www.superbikefactory.co.uk":["/used-bikes/ducati"],"www.bikebound.com":["/"],"www.theparking-motorbike.eu":["/"],"motos.coches.net":["/"],"www.motos.net":["/"],"www.milanuncios.com":["/motos-de-carretera/ducati.htm"],"www.classic-trader.com":["/uk/motorcycles/search"]}.items():
    try: n=buscar.Normas(host)
    except Exception as e: p(host,"robots:",type(e).__name__,str(e)[:60]); continue
    for r in rutas:
        u=f"https://{host}{r}"
        if not n.deja(u): p(u,"ROBOTS NO"); continue
        time.sleep(2.5)
        try: c,f,h=leer(u,3_000_000); p(u,c,f[:110],len(h),"| £",len(re.findall("£",h)),"| next",'__NEXT_DATA__' in h,"| ld",h.count("application/ld+json"),"|",re.sub(r"\s+"," ",(re.search(r"<title[^>]*>(.*?)</title>",h,re.S) or [0,""])[1])[:90]); p("   enlaces",list(dict.fromkeys(re.findall(r'href="([^"]*(?:ducati|bikes?|motor)[^"]*)"',h)))[:12])
        except urllib.error.HTTPError as e: p(u,e.code)
        except Exception as e: p(u,type(e).__name__,str(e)[:80])
