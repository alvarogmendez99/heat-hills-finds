"""Busca gangas entre TODOS los coches corrientes de AutoScout24, sin lista de modelos. Lo lanza gangas.yml.

1. Recorre, marca a marca, los anuncios publicados en las últimas 24-48 h en siete países.
2. Ordena los grupos (modelo, motor, potencia y año) por lo baratos que son frente a sus iguales de Europa.
3. Pregunta cuánto se pide en España por esos mismos grupos y calcula lo que quedaría.
4. Guarda en gangas.json solo los que dejan dinero y vuelve a mirar si los ya guardados siguen a la venta.

Solo entra en las páginas de listado que robots.txt permite, se identifica y va despacio. Las fichas de los anuncios no las permite, y no entra:
por eso una avería solo se conoce si sale en el título.
La memoria (precios de Europa y España) vive en memoria/, que GitHub guarda entre pasadas y no se sube al repositorio.
"""
import json, os, re, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import anadir, buscar, mercado
AQUI = Path(__file__).resolve().parent; MEM = AQUI / "memoria"; F = AQUI / "gangas.json"; A = "https://www.autoscout24.de/lst/"
EU = "cy=A%2CB%2CD%2CF%2CI%2CL%2CNL"; MIN = 1500; TOPE = 30000; TOPE_JOYA = 40000; MAXIMO = 900
T_EU, T_ES, T_VIVOS = (int(x) * 60 for x in os.environ.get("MINUTOS", "45,50,12").split(","))      # minutos para cada fase
DIAS_ES = 12; DIAS_EU = 20; DIAS_SIN_VER = 6
MARCAS = "volkswagen opel fiat bmw mercedes-benz peugeot renault ford audi citroen skoda toyota hyundai dacia seat kia nissan mini jeep volvo mazda suzuki alfa-romeo land-rover smart mg mitsubishi lancia cupra jaguar ds-automobiles honda abarth porsche chevrolet subaru lexus saab ssangyong infiniti chrysler dodge daihatsu".split()
NOMBRE = {"ds-automobiles": "DS"}
HOY = date.today(); AHORA = datetime.now(timezone.utc)
SANO = re.compile(r"(unfall|schaden|schade|accident|sinistr|defekt)(s|en)?[- ]?(frei|vrij|free)|(kein|keine|ohne|sans|nessun|geen|zonder) (unfall|schaden|accident|schade|incident|defekt)\w*|non accident\w*|never accident\w*", re.I)
NO = re.compile(r"ausschlacht|ersatzteil|teiletr[aä]ger|pour pi[eè]ces|ricambi|onderdelen|rechtslenker|\brhd\b|volante a destra|volant [aà] droite|leasing|\bmiete\b|\babo\b|finanzierung|\bsuche\b|projekt|tax free|ex rent|anzahlung|noleggio|taxi", re.I)
# Averías que se leen en el título: [qué buscar, cómo se cuenta, arreglo estimado para un coche corriente]
AVERIA = [(re.compile(r"motorsch|motorprob|motor (defekt|kaputt|stuk|def)|moteur (hs|cass|[aà] refaire)|motore (rotto|fuso|da rifare|ko)|kein kompress|zylinderkopf|joint de culasse|steuerkette|kette gerissen|zahnriemen gerissen", re.I), "Avería de motor", 4000),
 (re.compile(r"getriebesch|getriebe(probl| defekt| kaputt)|bo[iî]te (hs|cass)|cambio (rotto|da rifare)|versnellingsbak", re.I), "Avería de caja de cambios", 2500),
 (re.compile(r"turbo ?(schaden|defekt|hs|rotto|kaputt)|turbolader def|kupplung ?(defekt|def)|embrayage hs|frizione da|injekt\w+ def|injecteur hs", re.I), "Avería de turbo, embrague o inyección", 1800),
 (re.compile(r"unfall|hagel|accident|sinistr|incident|schade\b|\bschaden", re.I), "Golpe o granizo", 2500),
 (re.compile(r"defekt|bastler|en panne|\bhs\b|non roulant|non marciante|da riparare|[aà] r[eé]parer|[aà] bricoler|ohne t[uü]v|kein t[uü]v|sans ct|lees tekst|nicht fahrbereit|f[aä]hrt nicht|springt nicht", re.I), "Algo no funciona, el título no dice qué", 2000)]
COMB = {"d": ("diésel", "D"), "b": ("gasolina", "B"), "e": ("eléctrico", "E"), "2": ("híbrido", "2"), "3": ("híbrido diésel", "3"), "l": ("GLP", "L"), "c": ("gas natural", "C")}
NUEVO_A_USADO = [.95, .85, .78, .72, .66, .60, .55, .50, .46, .43, .40, .37, .34]
log = lambda *a: print(*a, flush=True)
# El portal tarda en contestar: se esperan tres respuestas a la vez, pero nunca sale más de una petición cada PAUSA segundos
RITMO = buscar.PAUSA; buscar.PAUSA = 0; _l = threading.Lock(); _sig = [0.0]
def datos(u, normas):
    with _l: t = max(time.time(), _sig[0]); _sig[0] = t + RITMO
    time.sleep(max(0, t - time.time())); return buscar.datos(u, normas)
def sl(s): return re.sub(r"[^a-z0-9]+", "-", "".join({"ä": "ae", "ö": "oe", "ü": "ue", "é": "e", "è": "e", "ë": "e", "ê": "e", "!": ""}.get(c, c) for c in s.lower())).strip("-")
def lee(n, x): f = MEM / n; return json.loads(f.read_text(encoding="utf-8")) if f.exists() else x
def pon(n, x): MEM.mkdir(exist_ok=True); (MEM / n).write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

def anuncio(x, marca):
    """Un anuncio del listado con lo que hace falta para las cuentas, o None si no sirve."""
    r = buscar.coche(x); v = x["vehicle"]
    if not r or not r["cv"] or not v.get("model") or (x.get("price") or {}).get("isConditionalPrice") or r["a"] < 1995 or not 1000 < r["k"] < 400000: return None
    d = {y.get("iconName"): y.get("data", "") for y in x.get("vehicleDetails", [])}; co = re.search(r"(\d+)\s*g/km", d.get("leaf", "")); cc = re.sub(r"\D", "", (v.get("engineDisplacementInCCM") or "").replace("cm³", ""))
    txt = (v.get("modelVersionInput") or "")[:90]; fu = (x.get("tracking") or {}).get("fuelType") or ""
    if fu not in COMB or NO.search(txt): return None
    ma = NOMBRE.get(marca, v["make"]); r.update(ma=ma, sm=marca, mo=v["model"], fu=fu, co=int(co[1]) if co else 0, cc=int(cc or 0), mt=(v.get("motorTypeName") or "").strip(), x=txt, pt=1 if (x.get("seller") or {}).get("type") == "PrivateSeller" else 0, ro=1 if v.get("isCurrentlyDamaged") else 0, ch=1 if (x.get("tracking") or {}).get("priceLabel") == "top-price" else 0, au=1 if "utom" in (v.get("transmission") or "") else 0)
    return r

grupo = lambda x: f'{x["sm"]}|{x["mo"]}|{x["fu"]}|{x["cv"]}|{x["a"]}'

def europa(normas, vistos, fallos):
    """Página 1 de todas las marcas, luego la 2, y así: una marca se acaba cuando llega a lo ya visto."""
    t0 = time.time(); vivas = {m: 1 for m in MARCAS}; fuera = {}; derecha = set(); paginas = 0; cerrado = []
    def una(m):
        if cerrado or time.time() - t0 > T_EU: return None
        n = vivas[m]
        try:
            p = datos(f"{A}{m}?atype=C&{EU}&damaged_listing=include&ustate=N%2CU&pricefrom=3000&priceto=34000&adage=2&sort=age&desc=1" + (f"&page={n}" if n > 1 else ""), normas)
            d = datos(f"{A}{m}?atype=C&{EU}&adage=2&eq=48", normas).get("listings") or [] if n == 1 and (p.get("numberOfResults") or 0) > 20 else []
            return m, n, p, {x["id"] for x in d} if len(d) < 20 else set()
        except buscar.Cerrado as e: cerrado.append(1); fallos.append(str(e)); return None
        except Exception as e: fallos.append(f"{m} {n}: {type(e).__name__}"); return m, n, None, set()
    with ThreadPoolExecutor(3) as ex:
        while vivas and not cerrado and time.time() - t0 < T_EU:
            for z in ex.map(una, list(vivas)):
                if not z: continue
                m, n, p, d = z; derecha |= d
                if not p: vivas.pop(m); continue
                paginas += 1; l = p.get("listings") or []; ya = sum(1 for x in l if x["id"] in vistos)
                for x in l:
                    vistos[x["id"]] = HOY.isoformat()
                    try: r = anuncio(x, m)
                    except (KeyError, TypeError, ValueError): r = None
                    if r: fuera[r["id"]] = r
                if n >= min(p.get("numberOfPages") or 1, 190) or ya >= 18: vivas.pop(m)
                else: vivas[m] = n + 1
    log(f"Europa: {len(fuera)} anuncios útiles en {paginas} páginas; marcas a medias: {len(vivas)}"); return fuera, derecha

def espana(g, normas):
    """Lo que se pide en España por el mismo modelo, combustible y potencia, de un año antes a uno después."""
    sm, mo, fu, cv, a = g.split("|"); kw = int(cv) * .7355; a = int(a); l = []
    u = f"{A}{sm}/{sl(mo)}?atype=C&cy=E&damaged_listing=exclude&ustate=N%2CU&fregfrom={a - 1}&fregto={a + 1}&fuel={COMB[fu][1]}&powertype=kw&powerfrom={int(kw * .93)}&powerto={int(kw * 1.07) + 1}"
    for n in (1, 2):
        p = datos(u + (f"&page={n}" if n > 1 else ""), normas); l += p.get("listings") or []
        if n >= (p.get("numberOfPages") or 1): break
    v = {(x["a"], x["k"], x["p"], x["cv"]) for x in (anuncio(y, sm) for y in l) if x and x["mo"] == mo and x["p"] > 900 and not x["ro"] and not averia(x)[0]}
    return sorted(v)

def averia(x):
    t = SANO.sub(" ", x["x"])
    for r, n, e in AVERIA:
        if r.search(t): return n, e
    return ("Anunciado como averiado, no dice qué", 2500) if x.get("ro") else ("", 0)

def tipo(x):
    """Impuesto de matriculación de Cataluña por CO2; sin dato, por combustible y potencia, tirando a caro."""
    if x["fu"] == "e": return 0
    c = x["co"] or ({"d": 118, "2": 110, "3": 110}.get(x["fu"], 128) + max(0, x["cv"] - 90) * (.35 if x["fu"] == "d" else .45))
    return 0 if c <= 120 else .0475 if c < 160 else .0975 if c < 200 else .16

def circulacion(x):
    """Cuota de Barcelona por caballos fiscales, con la fórmula de Tráfico para cuatro tiempos."""
    if x["fu"] == "e": return 0
    cc = x["cc"] or x["cv"] * 13; cil = 3 if cc < 1250 else 4 if cc < 2500 else 6; f = .08 * (cc / cil) ** .6 * cil
    return 25.24 if f < 8 else 68.16 if f < 12 else 143.88 if f < 16 else 179.22 if f < 20 else 224

def nombre(x):
    m = x["mt"] or (re.search(r"\b\d[.,]\d ?(?:TDI|TSI|TFSI|FSI|HDI|BlueHDi|dCi|TCe|CDTI|CRDi|T-GDI|GDI|JTDm?|Multijet|MJT|TDCi|EcoBoost|EcoBlue|PureTech|D-4D|CDI|VTi|THP|T-Jet|TwinAir|VVT-i)\b", x["x"], re.I) or [""])[0].replace(",", ".")
    if not m and x["cc"] and not re.search(r"\d{2,3}", x["mo"]): m = f'{x["cc"] / 1000:.1f}' + (" diésel" if x["fu"] == "d" else "")
    m = "" if m.lower() in x["mo"].lower() else m
    if m.lower().startswith(x["mo"].lower()): return f'{x["ma"]} {m}'      # «420» y «420d»
    return f'{x["ma"]} {x["mo"]} {m}'.strip()

def cuentas(x, es, arreglo):
    """Aproximación de lo que hará la página: sirve para no mandar al móvil los que no van a salir."""
    e = HOY.year - x["a"]; t = tipo(x); base = (.1 if e > 12 else [1, 1, .84, .67, .56, .47, .39, .34, .28, .24, .19, .17, .13][max(0, e)]) * nuevo(x, es)
    c = x["p"] + 900 + 375 + 150 + base / (1.21 + t) * t * 1.15 + (x["p"] * .05 if e < 10 and x["pt"] else 0) + 650 + arreglo + circulacion(x) / 2
    k = .7 if x["k"] >= 300000 else .8 if x["k"] >= 250000 else .9 if x["k"] >= 200000 else 1; g = (es[0] + es[1]) / 2 * .9 * k - c
    return (g * .81 if g > 0 else g), c
nuevo = lambda x, es: round(min(90000, max(9000, es[1] / NUEVO_A_USADO[min(12, max(0, HOY.year - x["a"]))])) / 500) * 500

def evalua(x, M, E):
    """Ficha de la ganga para la web, o None si no compensa."""
    l = M.get(grupo(x)); v = mercado.parecidos([list(y) for y in l["l"]], x["a"], x["k"], x["cv"]) if l else []
    if not v: return None
    es = [round(mercado.pct(v, .25)), round(mercado.pct(v, .5)), len(v)]; av, arr = averia(x); arr = max(arr, round(es[1] * .2 / 500) * 500) if av else 0      # en uno caro, todo cuesta más
    if x["p"] < es[0] * (.2 if av else .45): return None             # regalado y sin explicación: casi siempre es una estafa
    m, c = cuentas(x, es, arr)
    if m < MIN * .8 or c > TOPE_JOYA * 1.05 or c > TOPE * 1.05 and m / c < .35: return None
    n = nombre(x); w = mercado.parecidos([y[:4] for y in E.get("|".join(grupo(x).split("|")[:3]), [])], x["a"], x["k"], x["cv"])
    t = [f'{x["cv"]} CV', COMB[x["fu"]][0]] + (["automático"] if x["au"] else []) + (["vende un particular"] if x["pt"] else [])
    fi = dict(n=nuevo(x, es), t=tipo(x), iv=circulacion(x), m=n.replace(f'{x["ma"]} ', "", 1) + f', {COMB[x["fu"]][0]}'); fi.update(d=1) if x["fu"] in "d3" else fi.update(e=1) if x["fu"] == "e" else None
    r = dict(n=n, m=x["ma"], f=f'{n} {x["cv"]} CV {x["a"]}', a=x["a"], k=x["k"], p=x["p"], o="", c=x["c"], l=x["l"], d=HOY.isoformat(), t=", ".join(t) + (f". {av}. Arreglo estimado: {f'{arr:,}'.replace(',', '.')} €" if av else ""), u=x.get("u") or f'https://www.autoscout24.de/angebote/{x["sm"]}-{x["id"]}', v=2, r=0, i=x["i"], q=HOY.isoformat(), es=es, fi=fi, gr=grupo(x), id=x["id"], h=AHORA.isoformat(timespec="minutes"), rt=round(100 * m / c))
    if av: r["av"] = arr
    if w: r["g"] = round(mercado.pct(w, .5))
    r.update({y: x[y] for y in ("wa", "tl", "vd") if x.get(y)}); return r

def siguen(G, normas, fallos):
    """Vuelve a buscar cada ganga por su modelo, año y precio: si no aparece dos veces seguidas, se ha vendido."""
    t0 = time.time(); n = 0
    for c in sorted(G.values(), key=lambda c: c["h"]):
        if time.time() - t0 > T_VIVOS or (AHORA - datetime.fromisoformat(c["h"])).total_seconds() < 10 * 3600: break
        sm, mo, fu, cv, a = c["gr"].split("|")
        try: p = datos(f'{A}{sm}/{sl(mo)}?atype=C&{EU}&damaged_listing=include&ustate=N%2CU&fregfrom={a}&fregto={a}&fuel={COMB[fu][1]}&pricefrom={int(c["p"] * .85)}&priceto={c["p"] + 50}&kmfrom={max(0, c["k"] - 2500)}&kmto={c["k"] + 2500}', normas)
        except buscar.Cerrado as e: fallos.append(str(e)); break
        except Exception as e: fallos.append(f"{mo}: {type(e).__name__}"); c["h"] = AHORA.isoformat(timespec="minutes"); continue
        n += 1; c["h"] = AHORA.isoformat(timespec="minutes"); x = next((y for y in p.get("listings") or [] if y["id"] == c["id"]), None)
        if not x: c["no"] = c.get("no", 0) + 1; continue
        c.pop("no", None); c["d"] = HOY.isoformat(); q = int((x.get("tracking") or {}).get("price") or 0)
        if q and q < c["p"]: c["t"] = re.sub(r"\. Bajó de [\d.]+ €", "", c["t"]) + f'. Bajó de {c["p"]:,} €'.replace(",", "."); c["p"] = q
    log(f"Siguen a la venta: {n} mirados, {sum(1 for c in G.values() if c.get('no'))} sin aparecer")

def main():
    fallos = []; normas = buscar.Normas("www.autoscout24.de"); lim = lambda d: (HOY - timedelta(days=d)).isoformat()
    vistos = {k: d for k, d in lee("vistos.json", {}).items() if d >= lim(5)}; M = {k: x for k, x in lee("espana.json", {}).items() if x["d"] >= lim(DIAS_ES + 10)}
    E = {k: [y for y in l if y[4] >= lim(DIAS_EU)][-400:] for k, l in lee("europa.json", {}).items()}; cola = {k: x for k, x in lee("cola.json", {}).items() if x["_d"] >= lim(4)}
    eu, derecha = europa(normas, vistos, fallos)
    for x in eu.values(): E.setdefault("|".join(grupo(x).split("|")[:3]), []).append([x["a"], x["k"], x["p"], x["cv"], HOY.isoformat()]); x["_d"] = HOY.isoformat()
    fuera = derecha | set(json.loads((AQUI / "descartados.json").read_text(encoding="utf-8"))); cola.update(eu); cola = {k: x for k, x in cola.items() if k not in fuera}
    # Qué grupos preguntar antes en España: los que más dejarían, a ojo, descontando unos 2.400 € fijos de traerlo y matricularlo
    med = lambda l, x: (lambda v: mercado.pct(v, .5) if v else 0)(mercado.parecidos([y[:4] for y in l], x["a"], x["k"], x["cv"])); raz = {}
    for x in cola.values():                                          # cuánto más se pide en España que en Europa por cada modelo ya preguntado
        g = grupo(x); b = "|".join(g.split("|")[:3]); a1, a2 = med(M[g]["l"], x) if g in M else 0, med(E.get(b, []), x)
        if a1 and a2: raz.setdefault(b, []).append(a1 / a2)
    nota = {}
    for x in cola.values():
        g = grupo(x); b = "|".join(g.split("|")[:3])
        if g in M and M[g]["d"] >= lim(DIAS_ES): continue
        q = raz.get(b); eu50 = med(E.get(b, []), x) or x["p"] * (1.15 if x["ch"] else 1.05); arr = averia(x)[1]
        nota[g] = max(nota.get(g, -9), (.9 * eu50 * (sum(q) / len(q) if q else 1.08) - x["p"] - 2400 - arr) / (x["p"] + 2400 + arr))
    t0 = time.time(); hechos = vacios = 0; cerrado = []
    def pregunta(g):
        if cerrado or time.time() - t0 > T_ES: return g, None
        try: return g, espana(g, normas)
        except buscar.Cerrado as e: cerrado.append(1); fallos.append(str(e)); return g, None
        except Exception as e: fallos.append(f"{g}: {type(e).__name__} {getattr(e, 'code', '')}"); return g, []
    with ThreadPoolExecutor(3) as ex:
        for g, l in ex.map(pregunta, sorted(nota, key=nota.get, reverse=True)):
            if l is not None: M[g] = {"d": HOY.isoformat(), "l": l}; hechos += 1; vacios += not l
    log(f"España: {hechos} grupos preguntados de {len(nota)}, {vacios} sin anuncios iguales; {len(M)} en memoria")
    G = {c["id"]: c for c in (json.loads(F.read_text(encoding="utf-8")) if F.exists() else []) if c["id"] not in fuera}; antes = set(G)
    for i, x in cola.items():
        r = evalua(x, M, E)
        if r: r["q"] = G[i]["q"] if i in G else r["q"]; G[i] = r if i not in G or i in eu else G[i]
    siguen(G, normas, fallos)
    v = [c for c in G.values() if c.get("no", 0) < 2 and c["d"] >= lim(DIAS_SIN_VER)]; v = sorted(v, key=lambda c: -c["rt"])[:MAXIMO]; claves = set(); u = []
    for c in v:                                                      # el mismo coche anunciado dos veces
        k = (c["f"], c["k"], c["p"])
        if k not in claves: claves.add(k); u.append(c)
        c.pop("w", None); c.update(w=1) if c["q"] >= lim(1) else None
    F.write_text(json.dumps(u, ensure_ascii=False, indent=0), encoding="utf-8")
    (AQUI / "gangas_info.json").write_text(json.dumps(dict(hora=AHORA.isoformat(timespec="minutes"), dia=HOY.isoformat(), nuevos=len({c["id"] for c in u} - antes), leidos=len(eu), grupos=len(M))), encoding="utf-8")
    hechas = {i for i, x in cola.items() if grupo(x) in M}; pon("vistos.json", vistos); pon("espana.json", M); pon("europa.json", {k: l for k, l in E.items() if l}); pon("cola.json", {k: x for k, x in cola.items() if k not in hechas})
    log(f"{len(u)} gangas guardadas, {len({c['id'] for c in u} - antes)} nuevas, {sum(1 for c in u if c.get('av'))} con avería | fallos {len(fallos)}: {fallos[:12]}")
    for c in u[:25]: log(f'  {c["rt"]:>3} %  {c["n"]} {c["cv"] if "cv" in c else ""} {c["a"]}, {c["k"]} km, {c["p"]} € ({c["c"]}) | España {c["es"]} | {c["t"]}')

if __name__ == "__main__": main()
