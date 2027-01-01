"""Mete en guardados.json lo encontrado en AutoScout24 y retira lo que ya no sale.
Uso: python3 anadir.py resultados.txt
El archivo lleva, por cada búsqueda de busquedas.json, una cabecera y sus anuncios en orden de precio:
# golf-gti completa          (o «parcial» si no están todos los anuncios de la página: entonces no retira nada)
título | MM/AAAA | km | precio | CV | PAÍS, ciudad | dirección de la foto, o solo sus dos códigos uuid_uuid
Reino Unido (PistonHeads) va aparte, con el nombre ya puesto como en la web:
# uk
Honda S2000 | 2006 | 70000 | 19999 | Peterborough | https://www.pistonheads.com/buy/listing/21175695"""
import json, re, statistics, sys
from datetime import date, timedelta
from pathlib import Path
import mercado
AQUI = Path(__file__).parent; HOY = date.today().isoformat()
PAIS = {"DE": "Alemania", "NL": "Países Bajos", "BE": "Bélgica", "FR": "Francia", "IT": "Italia", "AT": "Austria", "LU": "Luxemburgo"}
MAL = re.compile(r"schaden|defekt|bastler|unfall|ersatzteil|ausschlacht|schade|accident|sinistr|en panne|\bhs\b|ricambi|incidentat|rechtslenker|\brhd\b|volante a destra|motorprobleem|projekt|lees tekst|ohne t[uü]v|export only", re.I)
UU = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
DETALLE = [(r"leder|cuir|pelle|leer\b", "cuero"), (r"recaro", "Recaro"), (r"xenon|xénon", "xenón"), (r"dsg|automat|\baut\b|smg|\bdct\b", "automático"), (r"scheckheft|suivi|historie|gedocumenteerd", "con historial, dice el título"), (r"1\.? ?hand|1e eigenaar", "un dueño, dice el título"), (r"getunt|stage ?\d|tuning|tracktool", "modificado")]
num = lambda s: int(re.sub(r"\D", "", re.sub(r"[.,]\d{2}(?!\d)", "", s)) or 0)

def leer(txt):
    ide = None; fuera = {}
    for l in txt.splitlines():
        l = l.strip()
        if l.startswith("#"):
            p = l[1:].split(); ide = p[0]; fuera[ide] = {"completa": "completa" in p, "l": []}; continue
        c = [x.strip() for x in l.split("|")]
        if ide == "uk":
            if len(c) == 6 and re.fullmatch(r"https://www\.pistonheads\.com/buy/listing/\d+", c[5]) and re.fullmatch(r"(19|20)\d\d", c[1]): fuera[ide]["l"].append(dict(n=c[0], m=c[0].split()[0], f=c[0], a=int(c[1]), p=num(c[3]), l=c[4], t="", u=c[5], i="", d=HOY, mi=num(c[2]) or None, s="", w=1, q=HOY))
            continue
        if ide is None or len(c) < 7: continue
        t = " ".join(c[:-6]); reg, km, pr, cv, sitio, foto = c[-6:]
        u = re.search(f"({UU})(?:_({UU}))?", foto); a = re.search(r"(\d{4})$", reg)
        if not u or not a: continue
        pais, _, lugar = sitio.partition(","); lugar = re.sub(r"^[\s\d\w]*\d[\w ]{0,6},?\s+", "", lugar.strip()) or lugar.strip()
        fuera[ide]["l"].append(dict(t=t, a=int(a[1]), k=num(km), p=num(pr), cv=num(cv), c=PAIS.get(pais.strip()[:2]), l=re.split(r",| - ", lugar)[0].strip().title()[:30], id=u[1], i=f"https://prod.pictures.autoscout24.net/listing-images/{u[1]}_{u[2]}.jpg/720x540.webp" if u[2] else ""))
    return fuera

def nombre(b, x):
    if MAL.search(x["t"]) or re.search(b.get("no", "(?!)"), x["t"], re.I) or not b["a"][0] <= x["a"] <= b["a"][1] or not b["cv"][0] <= x["cv"] <= b["cv"][1]: return None
    return next((n[1] for n in b["n"] if re.search(n[0], x["t"], re.I) and (len(n) < 3 or n[2][0] <= x["cv"] <= n[2][1]) and (len(n) < 4 or n[3][0] <= x["a"] <= n[3][1])), None)

def mete_uk(l):
    """Añade o pone al día los coches de PistonHeads. Devuelve cuántos son nuevos."""
    F = AQUI / "guardados_uk.json"; k = json.loads(F.read_text(encoding="utf-8")); P = {c["u"]: c for c in k}; z = 0
    for x in l:
        c = P.get(x["u"])
        if c: c.update(p=x["p"] or c["p"], d=HOY, i=x.get("i") or c["i"], mi=c.get("mi") or x.get("mi"), s=c.get("s") or x.get("s", ""), l=c["l"] or x["l"])
        elif 1000 < x["p"] < 150000 and not MAL.search(x["n"]): c = {**x, "d": HOY, "w": 1, "q": HOY}; k.append(c); P[x["u"]] = c; z += 1
    lim = (date.today() - timedelta(days=3)).isoformat()
    for c in k:
        if "q" in c and c["q"] < lim: c.pop("w", None)
    F.write_text(json.dumps(k, ensure_ascii=False, indent=0), encoding="utf-8"); return z

def main(f):
    fuera = leer(Path(f).read_text(encoding="utf-8")); uk = fuera.pop("uk", None)
    if uk: print(f"Reino Unido: {mete_uk(uk['l'])} nuevos")
    mete(fuera)

def mete(fuera, derecha=()):
    B = {b["id"]: b for b in json.loads((AQUI / "busquedas.json").read_text(encoding="utf-8"))["europa"]}
    d = json.loads((AQUI / "guardados.json").read_text(encoding="utf-8")); por = {re.search(UU, c["u"])[0]: c for c in d if "autoscout24" in c["u"] and re.search(UU, c["u"])}
    derecha = set(derecha) | set(json.loads((AQUI / "descartados.json").read_text(encoding="utf-8")))      # los que hemos tirado a mano no vuelven
    for i in [i for i in por if i in derecha]: d.remove(por.pop(i))
    clave = lambda c: (c["n"], c["a"], c["k"], c["p"]); ya = {clave(c) for c in d}; cuenta = dict(nuevos=0, revisados=0, bajadas=0, retirados=0); nuevos = []; quitar = []
    for ide, r in fuera.items():
        if ide not in B: print("Búsqueda desconocida:", ide); continue
        b = B[ide]; vistos = {x["id"] for x in r["l"]}; grupos = {}
        for x in r["l"]: grupos.setdefault(nombre(b, x), []).append(x["p"])
        for x in r["l"]:
            if x["id"] in derecha: continue
            n = nombre(b, x)
            if x["id"] in por:
                c = por[x["id"]]; cuenta["revisados"] += 1; c.pop("no", None)
                if x["p"] and x["p"] < c["p"]: c["t"] = re.sub(r"\.? ?Bajó de [\d.]+ €", "", c["t"]) + f". Bajó de {c['p']:,} €".replace(",", "."); c["t"] = c["t"].lstrip(". "); cuenta["bajadas"] += 1
                c["p"] = x["p"] or c["p"]; c["d"] = HOY; c["i"] = x["i"] or c["i"]; c.update({y: x[y] for y in ("wa", "tl", "vd") if x.get(y)}); continue
            if not n or not x["c"] or not 1500 <= x["p"] <= b.get("pmax", 40000) or not 1000 < x["k"] < 250000: continue
            t = ", ".join([f"{x['cv']} CV"] + [v for pat, v in DETALLE if re.search(pat, x["t"], re.I)])
            ref = mercado.parecidos([[y["a"], y["k"], y["p"], y["cv"]] for y in r["l"]], x["a"], x["k"], x["cv"]) if b.get("ficha") else grupos[n]
            if ref and x["p"] < .62 * statistics.median(ref): t += ". Precio sospechoso, mucho más bajo que los demás: puede ser una estafa. No pagues señal sin verlo"
            c = dict(n=n, m=n.split()[0], f=b.get("fs", {}).get(n, b["f"]), a=x["a"], k=x["k"], p=x["p"], o="", c=x["c"], l=x["l"], d=HOY, t=t, u=x.get("u") or f"https://www.autoscout24.de/angebote/{b['slug']}-{x['id']}", v=2, r=0, i=x["i"], q=HOY); c.update({y: x[y] for y in ("wa", "tl", "vd") if x.get(y)})
            if clave(c) in ya: continue
            ya.add(clave(c)); d.append(c); por[x["id"]] = c; nuevos.append(c); cuenta["nuevos"] += 1
        # Página entera y por precio: si uno más barato que el último no sale dos veces seguidas, se ha vendido
        if r["completa"] and len(r["l"]) >= 8:
            tope = r["l"][-1]["p"]; nombres = {n[1] for n in b["n"]}
            for i, c in list(por.items()):
                if c["n"] in nombres and i not in vistos and c["p"] < tope and c["k"] <= b["km"] and b["a"][0] <= c["a"] <= b["a"][1]:
                    c["no"] = c.get("no", 0) + 1
                    if c["no"] > 1: quitar.append((i, c))
    if len(quitar) <= 40:      # si faltan muchos a la vez, es más fácil que haya fallado la lectura
        for i, c in quitar: d.remove(c); cuenta["retirados"] += 1
    lim = (date.today() - timedelta(days=20)).isoformat(); rec = (date.today() - timedelta(days=3)).isoformat()
    d = [c for c in d if "autoscout24" not in c["u"] or (c["d"] or HOY) >= lim]
    for c in d:
        if "q" in c:
            if c["q"] >= rec: c["w"] = 1
            else: c.pop("w", None)
    (AQUI / "guardados.json").write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding="utf-8")
    print(", ".join(f"{v} {k}" for k, v in cuenta.items()))
    for c in nuevos[:40]: print(f"  {c['n']} {c['a']}, {c['k']} km, {c['p']} €, {c['l']} ({c['c']})")
    return cuenta

if __name__ == "__main__": main(sys.argv[1])
