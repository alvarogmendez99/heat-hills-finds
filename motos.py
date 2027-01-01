"""Motos europeas en venta en Reino Unido (Gumtree) y lo que se pide aquí por las mismas (Motos.net y AutoScout24). Lo lanza gangas.yml.

Guarda motos.json con el precio ya en euros. Solo lee las páginas que permite robots.txt: en Gumtree, la primera de cada búsqueda.
Si hay menos de 3 anuncios españoles parecidos compara con Italia, Francia y Alemania, y la ficha lo dice (er=1).
"""
import html, json, re, time, urllib.error
from datetime import date, timedelta
from pathlib import Path
import buscar, gangas, mercado
from actualizar import cambio_libra
from comprobar import leer
AQUI = Path(__file__).resolve().parent; F = AQUI / "motos.json"; HOY = date.today(); TOPE = 10000; PAUSA = 2.5
log = lambda *a: print(*a, flush=True)
# marca | nombre en la web | qué dice el título | cilindrada típica. Gana la primera que encaje
LISTA = """Ducati|Paso|paso|906
Ducati|916|(?<!\\d )\\b916\\b(?!.*(monster|s4))|916
Ducati|748|\\b748|748
Ducati|996 / 998|\\b99[68]|996
Ducati|851 / 888|\\b(851|888)|888
Ducati|749 / 999|\\b(749|999)|999
Ducati|848|\\b848|849
Ducati|1098 / 1198|\\b1[01]98|1098
Ducati|899 / 959 / V2|\\b(899|959)|panigale v2|898
Ducati|1199 / 1299|\\b1[12]99|1199
Ducati|Sport Classic|sport ?classic|sport 1000|gt ?1000|paul smart|992
Ducati|Supersport 939 / 950|supersport.*(93[79]|9[45]0|201[7-9]|202)|(93[79]|9[45]0|201[7-9]|202\\d).*supersport|937
Ducati|900 SS|900.{0,4}(ss|sl|super ?sport)|super ?sport 900|ss ?900|904
Ducati|750 SS|750.{0,4}(ss|super ?sport|sport)|748
Ducati|600 SS|600.{0,4}(ss|super ?sport)|583
Ducati|ST2 / ST3 / ST4|\\bst ?[234]|944
Ducati|Monster 1100 / 1200|monster.*\\b1[012]\\d\\d|\\b1[012]\\d\\d.*monster|m1[12]00|1100
Ducati|Monster 821 / 937|monster.*(821|937)|(821|937).*monster|m ?821|821
Ducati|Monster 750 / 796 / 797|monster.*(7[59]\\d|800)|(7[59]\\d|800).*monster|m7[59]\\d|796
Ducati|Monster 600 a 696|monster.*6\\d\\d|6\\d\\d.*monster|m6[029]\\d|696
Ducati|Monster 900 / S4|monster.*(9\\d\\d|s4|1000)|(9\\d\\d|s4).*monster|m900|904
Ducati|Hypermotard|hyper ?motard|1078
Ducati|Multistrada|multistrada|1198
Ducati|Scrambler 800|scrambler|803
Ducati|Streetfighter|street ?fighter|1098
BMW|R45 / R65|\\br ?(45|65)\\b|649
BMW|R80|\\br ?80\\b|797
BMW|R80 GS / R100 GS|\\br ?(80|100) ?(gs|g/s)|980
BMW|R100|\\br ?100\\b|980
BMW|K75|\\bk ?75|740
BMW|K100|\\bk ?100\\b|987
BMW|K1|\\bk ?1\\b|987
BMW|R850 / R1100|\\br ?(850|1100)|1085
BMW|R1150 GS|\\br ?1150 ?(gs|adv)|1130
BMW|R1150 R / RT / RS|\\br ?1150|1130
BMW|R1200 GS|\\br ?1200 ?(gs|adv)|1170
BMW|R1200 R / RT / S|\\br ?1200|1170
BMW|R nineT|nine ?t|r9t|1170
BMW|S1000 RR|s ?1000 ?rr|999
BMW|F650 / F700 / F800 GS|\\bf ?(650|700|800|850) ?gs|798
Triumph|Thruxton|thruxton|865
Triumph|Bonneville|bonneville|\\bt1[02]0\\b|865
Triumph|Scrambler|scrambler|865
Triumph|Speed Triple|speed ?triple|1050
Triumph|Street Triple|street ?triple|675
Triumph|Daytona|daytona|955
Triumph|Tiger|tiger|1050
Triumph|Sprint|sprint|1050
Aprilia|RS 250|\\brs ?250|249
Aprilia|RSV4|rsv ?4|999
Aprilia|RSV Mille / 1000|rsv|mill?[ei]|998
Aprilia|Tuono V4|tuono.*(v4|1100)|v4.*tuono|1077
Aprilia|Tuono 1000|tuono|998
Aprilia|SL Falco|falco|998
Aprilia|Dorsoduro / Shiver|dorsoduro|shiver|750
KTM|Super Duke|super ?duke|999
KTM|950 / 990 Adventure|9[59]0.*adv|adv.*9[59]0|\\b9[59]0 ?(s|r)\\b|999
KTM|990 SMT / 950 SM|9[59]0 ?sm|\\bsmt?\\b.*9[59]0|999
KTM|RC8|rc ?8|1148
KTM|690 Duke / SMC|690|690""".split("\n")
LISTA = [(p[0], p[1], re.compile("|".join(p[2:-1]), re.I), int(p[-1])) for p in (l.split("|") for l in LISTA)]
BUSCAR = """ducati ducati-916 ducati-748 ducati-996 ducati-998 ducati-888 ducati-999 ducati-749 ducati-848 ducati-900ss ducati-supersport ducati-monster ducati-monster-900 ducati-monster-600 ducati-st4 ducati-st2 ducati-multistrada ducati-hypermotard ducati-sport-classic ducati-1098 ducati-paso
bmw-r80 bmw-r100 bmw-r65 bmw-k100 bmw-k75 bmw-r1100 bmw-r1150gs bmw-r1200gs bmw-r1200s bmw-r-ninet bmw-s1000rr bmw-f800gs bmw-motorrad
triumph-bonneville triumph-thruxton triumph-scrambler triumph-speed-triple triumph-street-triple triumph-daytona triumph-tiger triumph-sprint
aprilia aprilia-rsv-mille aprilia-rsv4 aprilia-tuono aprilia-rs250 aprilia-falco ktm-super-duke ktm-990-adventure ktm-950 ktm-rc8 ktm-690""".split()
ESP = """ducati ducati/monster ducati/748 ducati/996 ducati/998 ducati/749 ducati/999 ducati/848 ducati/1098 ducati/multistrada ducati/hypermotard ducati/supersport ducati/st2 ducati/st4 ducati/scrambler
bmw/r-80 bmw/r-100 bmw/k-75 bmw/k-100 bmw/r-1100-gs bmw/r-1100-r bmw/r-1100-rt bmw/r-1100-s bmw/r-1150-gs bmw/r-1150-r bmw/r-1150-rt bmw/r-1200-gs bmw/r-1200-r bmw/r-1200-rt bmw/r-nine-t bmw/s-1000-rr bmw/f-650-gs bmw/f-800-gs
triumph triumph/bonneville triumph/thruxton triumph/scrambler triumph/speed-triple triumph/street-triple triumph/daytona triumph/tiger triumph/sprint aprilia aprilia/rsv-1000 aprilia/rsv4 aprilia/tuono aprilia/dorsoduro aprilia/shiver ktm/super-duke ktm/690 ktm/990 ktm/950 ktm/rc8""".split()
SINPAPEL = re.compile(r"no (v5c?|log ?book|documents?|paperwork)|without (v5|log ?book)|\bcat(egory)? ?[abcdsn]\b|stolen|breaking|for parts|parts only|engine only|frame only|wanted|\bswap only|track ?(only|bike)|race ?bike|exhaust for|fairing|\btrike\b|replica kit", re.I)
PARADA = re.compile(r"project|spares|repair|non.?runner|not running|needs? (work|tlc|attention)|restor(e|ation)\b(?!ed)|barn ?find|seized|stored|recommission(?!ed)|unfinished", re.I)

def modelo(t, marca=""):
    t = re.sub(r"[_*!.,()]+", " ", html.unescape(t)); t = re.sub(r"\b(only|just)? ?[\d,]+ ?(miles|k)\b", " ", t, flags=re.I)
    v = re.findall(r"\b(748|851|888|916|996|998)", t)                # «748 (916 996 998)»: manda el primer número
    if len(v) > 1 and not re.search("monster|s4", t, re.I): t = re.sub(r"\b(748|851|888|916|996|998)\w*", lambda m: m[0] if m[1] == v[0] else "", t)
    for m, n, r, cc in LISTA:
        if (marca.lower() == m.lower() or re.search(rf"\b{m}\b", t, re.I)) and r.search(t): return m, n, cc
    return None

ult = [0.0]
def pagina(u, normas):
    if not normas.deja(u): return ""
    time.sleep(max(0, ult[0] + PAUSA - time.time())); ult[0] = time.time(); return leer(u, 5_000_000)[2]

def gumtree(fallos):
    g = buscar.Normas("www.gumtree.com"); fuera = {}
    for q in BUSCAR:
        try: h = pagina(f"https://www.gumtree.com/motorbikes-scooters/uk/{q}", g)
        except urllib.error.HTTPError as e:
            fallos.append(f"Gumtree {q}: {e.code}")
            if e.code in (401, 403, 429, 503): break
            continue
        except Exception as e: fallos.append(f"Gumtree {q}: {type(e).__name__}"); continue
        for art in re.findall(r"<article.*?</article>", h, re.S) or []:
            i = h.find(art); m = re.findall(r'href="(/p/[^"]+)"', h[max(0, i - 2500):i] + art); u = m[-1] if m else ""; de = lambda q: re.sub(r"<[^>]+>", "|", re.sub(r"<(style|svg).*?</\1>", "", (re.search(rf'data-q="{q}".*?</div>', art, re.S) or [""])[0], flags=re.S))
            t = html.unescape((re.search(r'data-q="tile-title"[^>]*>([^<]*)', art) or ["", ""])[1]).strip(); at = de("tile-attributes"); pr = re.sub(r"\D", "", de("tile-price").split(">", 1)[-1])
            if "/p/" not in u or not re.search(r"motorbike|scooter|motorcycle|/p/(ducati|bmw|triumph|aprilia|ktm)", u) or not pr: continue
            an = re.search(r"\|((?:19|20)\d\d)\|", at); mi = re.search(r"([\d,]+) miles", at); cc = re.search(r"(\d+) cc", at); im = re.search(r'src="(https://img\.gumtree\.com/[^"]+)"', art)
            if an: fuera[u] = dict(t=t, a=int(an[1]), mi=int(mi[1].replace(",", "")) if mi else 0, lib=int(pr), cc=int(cc[1]) if cc else 0, s="e" if "Trade" in at else "p", l=de("tile-location").split(">", 1)[-1].replace("|", "").strip()[:40], u="https://www.gumtree.com" + u, i=im[1] if im else "")
    return list(fuera.values())

def nudos(o):
    if isinstance(o, dict):
        if "year" in o and "price" in o and ("title" in o or "url" in o): yield o
        for v in o.values(): yield from nudos(v)
    elif isinstance(o, list):
        for v in o: yield from nudos(v)
def cifra(v):
    if isinstance(v, dict): v = next((v[k] for k in ("amount", "price", "value") if k in v), 0)
    return int(float(v)) if isinstance(v, (int, float)) or isinstance(v, str) and re.fullmatch(r"\d+(\.\d+)?", v) else 0

def espana(fallos):
    """Anuncios españoles por modelo: {(marca, modelo): {(año, km, precio)}}."""
    M = {}; g = buscar.Normas("motos.coches.net"); leidos = 0
    def mete(marca, t, a, k, p):
        m = modelo(t, marca)
        if m and p > 800 and a: M.setdefault(m[:2], set()).add((a, k, p))
    for s in ESP:
        for n in (1, 2, 3) if "/" in s else (1, 2, 3, 4, 5, 6):
            try: h = pagina(f"https://motos.coches.net/segunda-mano/{s}/" + (f"?pg={n}" if n > 1 else ""), g)
            except urllib.error.HTTPError as e: fallos.append(f"Motos.net {s}: {e.code}"); break
            except Exception as e: fallos.append(f"Motos.net {s}: {type(e).__name__}"); break
            m = re.search(r'__staticRouterHydrationData = JSON\.parse\((".*?")\);?\s*$', h[h.find("window.__staticRouterHydrationData"):h.find("</script>", h.find("window.__staticRouterHydrationData"))], re.S); l = []
            try: l = list(nudos(json.loads(json.loads(m[1])))) if m else []
            except ValueError as e: fallos.append(f"Motos.net {s}: {str(e)[:40]}")
            for x in l: mete(s.split("/")[0], str(x.get("title") or x.get("url")).replace("-", " "), cifra(x["year"]), cifra(x.get("km") or x.get("kms") or x.get("mileage") or 0), cifra(x["price"]))
            leidos += len(l)
            if len(l) < 20: break
    N = buscar.Normas("www.autoscout24.de"); eu = {}
    for marca in ("ducati", "bmw", "triumph", "aprilia", "ktm"):
        for n in range(1, 11):
            try: p = gangas.datos(f"https://www.autoscout24.de/lst-moto/{marca}?atype=B&cy=E" + (f"&page={n}" if n > 1 else ""), N)
            except Exception as e: fallos.append(f"AutoScout24 {marca}: {type(e).__name__}"); break
            for x in map(de_as, p.get("listings") or []): mete(marca, *x) if x else None
            if n >= (p.get("numberOfPages") or 1): break
        for a0, a1 in ((1975, 1994), (1995, 2000), (2001, 2006), (2007, 2014)):            # Italia, Francia y Alemania, para las que aquí no hay
            for n in (1, 2, 3, 4):
                try: p = gangas.datos(f"https://www.autoscout24.de/lst-moto/{marca}?atype=B&cy=D%2CI%2CF&fregfrom={a0}&fregto={a1}&pricefrom=1500" + (f"&page={n}" if n > 1 else ""), N)
                except Exception as e: fallos.append(f"AutoScout24 {marca}: {type(e).__name__}"); break
                for x in map(de_as, p.get("listings") or []):
                    m = modelo(x[0], marca) if x else None
                    if m and x[3] > 800: eu.setdefault(m[:2], set()).add(x[1:])
                if n >= (p.get("numberOfPages") or 1): break
    log(f"Motos.net: {leidos} anuncios leídos | con precio español: {len(M)} modelos, {sum(map(len, M.values()))} motos | europeas: {sum(map(len, eu.values()))}"); return M, eu

def de_as(x):
    v, tr = x["vehicle"], x.get("tracking") or {}; a = re.search(r"(\d{4})$", str(tr.get("firstRegistration") or "")); n = lambda k: int(re.sub(r"\D", "", str(tr.get(k) or "")) or 0)
    return (f'{v.get("model") or ""} {v.get("modelVersionInput") or ""}', int(a[1]), n("mileage"), n("price")) if a else None

def parecidas(l, a, k):
    """Precios de motos del mismo modelo: años cercanos en las modernas y más margen en las clásicas."""
    for da in ((2, 3) if HOY.year - a < 20 else (4, 7)):
        v = [p for y, km, p in l if abs(y - a) <= da and (not km or not k or abs(km - k) <= max(20000, k * .8))]
        if len(v) >= 3: return v
    return []

def circula(cc): return 8.84 if cc <= 125 else 15.14 if cc <= 250 else 30.29 if cc <= 500 else 60.58 if cc <= 1000 else 121.16      # Barcelona, 2026
def main():
    fallos = []; fx, _ = cambio_libra(); l = gumtree(fallos); M, EU = espana(fallos); hoy = HOY.isoformat(); lim = lambda d: (HOY - timedelta(days=d)).isoformat()
    G = {c["u"]: c for c in (json.loads(F.read_text(encoding="utf-8")) if F.exists() else [])}; antes = set(G); sin = {}; n = 0
    for x in l:
        m = modelo(x["t"]); p = round(x["lib"] * fx)
        if not m or SINPAPEL.search(x["t"]) or x["lib"] < 700 or p > TOPE: continue
        n += 1; ma, mo, cc = m; cc = x["cc"] if 40 < x["cc"] < 2500 else cc; k = round(x["mi"] * 1.609); er = 0; v = parecidas(M.get((ma, mo), ()), x["a"], k)
        if not v: v = parecidas(EU.get((ma, mo), ()), x["a"], k); er = 1
        if not v: sin[f"{ma} {mo}"] = sin.get(f"{ma} {mo}", 0) + 1; continue
        es = [round(mercado.pct(v, .25)), round(mercado.pct(v, .5)), len(v)]; par = PARADA.search(x["t"]); arr = 900 if par else 0
        if p < es[0] * (.2 if par else .35): continue
        nota = [f'£{x["lib"]:,}'.replace(",", "."), "vende un profesional" if x["s"] == "e" else "vende un particular"] + ([f"{cc} cc"])
        r = dict(n=f"{ma} {mo}", m=ma, f=f"{ma} {mo}", a=x["a"], k=k, p=p, o="", c="Reino Unido", l=x["l"], d=hoy, t=", ".join(nota) + (". Parada o para reparar, según el título. Arreglo estimado: 900 €" if par else "") + ". " + x["t"][:90], u=x["u"], v=1, r=0, i=x["i"], q=G.get(x["u"], {}).get("q", hoy), es=es, mt=1, cc=cc,
                 fi=dict(n=12000, t=.16, iv=circula(cc), m=f"{cc} cc"))
        if er: r["er"] = 1
        if par: r["av"] = arr
        G[x["u"]] = r
    for c in G.values(): c.pop("w", None); c.update(w=1) if c["q"] >= lim(1) else None
    v = [c for c in G.values() if c["d"] >= lim(8)]; F.write_text(json.dumps(v, ensure_ascii=False, indent=0), encoding="utf-8")
    log(f"Motos: {len(l)} leídas en Gumtree, {n} de los modelos buscados, {len(v)} guardadas, {len(set(c['u'] for c in v) - antes)} nuevas, {sum(1 for c in v if c.get('er'))} comparadas con Europa | sin precio: {sin} | fallos: {fallos[:12]}")
    for c in sorted(v, key=lambda c: c["p"] / c["es"][1])[:25]: log(f'  {c["n"]} {c["a"]}, {c["k"]} km, {c["p"]} € | {c["es"]} {"Europa" if c.get("er") else "España"} | {c["t"][:90]}')

if __name__ == "__main__": main()
