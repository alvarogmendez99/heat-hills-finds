"""Comprueba si cada anuncio guardado sigue a la venta y lo apunta en estado.json.

Se identifica con su nombre, respeta robots.txt, va despacio y, si un portal lo rechaza, deja de preguntarle:
esos coches quedan como «sin comprobar» y caducan antes.
"""
import html, json, re, sys, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
AGENTE = "HeatHillsFinds/1.0 (+https://alvarogmendez99.github.io/heat-hills-finds/)"
PAUSA = 2.5
VISTO = {}
HORAS = {"www.theparking.eu": 20}     # cada cuánto se repite; el resto, 5 h (la web se rehace cada 6)
VENDIDO = re.compile(r"(no longer available|has been sold|now sold|advert has expired|ad has been removed|n'est plus disponible|n’est plus disponible|annonce désactivée|"
    r"non è più disponibile|annuncio non disponibile|annuncio scaduto|nicht mehr verfügbar|anzeige gelöscht|niet meer beschikbaar|advertentie is verwijderd|"
    r"ogłoszenie nieaktualne|jest już nieaktualne|nie jest już dostępne|ya no está disponible|ilmoitus on poistunut|er ikke længere)", re.I)

def leer(url, tope=900_000):
    r = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "text/html", "Accept-Language": "en,es;q=0.8"})
    with urllib.request.urlopen(r, timeout=25) as f:
        return f.status, f.geturl(), f.read(tope).decode("utf-8", "replace")

def robots(host):
    rp = urllib.robotparser.RobotFileParser()
    try: rp.parse(leer(f"https://{host}/robots.txt")[2].splitlines()); return rp
    except urllib.error.HTTPError as e:
        if e.code in (404, 410): rp.parse([]); return rp
        return None
    except Exception: return None

def numero(url):
    n = re.findall(r"[a-zA-Z]?\d{6,}|ID[0-9A-Za-z]{5,}", url)
    return n[-1] if n else ""

def titulo(h):
    m = re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I); return re.sub(r"\s+", " ", m[1]).strip()[:110] if m else ""

def mira(url):
    """vivo, fuera, no (rechazado) o duda."""
    try: cod, fin, h = leer(url)
    except urllib.error.HTTPError as e:
        return ("fuera" if e.code in (404, 410) else "no" if e.code in (401, 403, 429, 503) else "duda"), str(e.code)
    except Exception as e: return "duda", type(e).__name__
    n = numero(url)
    if n and n not in fin: return "fuera", "redirige a " + fin[:90]
    v = VENDIDO.search(re.sub(r"<script.*?</script>", " ", h, flags=re.S | re.I))
    if v: return "fuera", f"dice «{v[0]}»"
    if "theparking.eu" in url:       # la ficha sigue ahí después de venderse: lo que cuenta es «Last seen»
        t = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", " ", h, flags=re.S | re.I)); m = re.search(r"Last seen[^0-9]{0,40}(\d{2})/(\d{2})/(\d{4})", t)
        if m: VISTO[url] = {"s": f"{m[3]}-{m[2]}-{m[1]}"}
        lema = url.split("/")[-2]; fo = next((x for x in re.findall(r"https://cloud\.leparking\.fr/[\w/.-]+?\.(?:jpg|webp)", h) if lema in x), "")
        if m and fo: VISTO[url]["im"] = fo
    VISTO.setdefault(url, {})["og"] = 1
    if not VISTO[url].get("im") and (fo := foto(h)): VISTO[url]["im"] = fo
    return "vivo", titulo(h)

def foto(h):
    """La foto principal que el propio anuncio enseña al compartirlo."""
    for m in re.findall(r"<meta[^>]+og:image[\"'][^>]*>", h)[:3]:
        c = re.search(r"""content=["'](https://[^"']+)["']""", m); u = html.unescape(c[1]) if c else ""
        if u and not re.search(r"logo|placeholder|default|no[-_]?image|sharing|favicon", u, re.I): return u
    return ""

def portal(host, urls):
    rp = robots(host); out = {}; mal = 0
    if rp is None: return {u: ("no", "sin robots.txt legible") for u in urls}
    for u in urls:
        if not rp.can_fetch(AGENTE, u): out[u] = ("no", "robots.txt"); continue
        if mal >= 2: out[u] = ("no", "portal cerrado"); continue
        out[u] = mira(u); mal = mal + 1 if out[u][0] == "no" else 0; time.sleep(PAUSA)
    return out

if __name__ == "__main__":
    ya = datetime.now(timezone.utc); hoy = ya.strftime("%Y-%m-%dT%H:%M"); por = {}; sin = set()
    for f in ("guardados.json", "guardados_uk.json", "motos.json"):
        if not (AQUI / f).exists(): continue
        for c in json.loads((AQUI / f).read_text(encoding="utf-8")):
            if not c.get("i"): sin.add(c["u"])
            if "facebook.com" in c["u"]: continue   # Facebook no admite visitas automáticas
            por.setdefault(urllib.parse.urlparse(c["u"]).netloc, []).append(c["u"])
    fich = AQUI / "estado.json"; est = json.loads(fich.read_text(encoding="utf-8")) if fich.exists() else {}
    def toca(h, u):
        x = est.get(u); lim = (ya - timedelta(hours=HORAS.get(h, 5))).strftime("%Y-%m-%dT%H:%M")
        return not x or x["e"] == "vivo" and (x["d"] < lim or u in sin and not x.get("og"))
    hay = {h: l for h, us in por.items() if (l := [u for u in us if toca(h, u)])}
    if not hay: sys.exit(print("Todo comprobado hace poco"))
    with ThreadPoolExecutor(len(hay)) as ex: res = dict(zip(hay, ex.map(lambda h: portal(h, hay[h]), hay)))
    for h, r in res.items():
        n = {}
        for u, (e, por_que) in r.items():
            n[e] = n.get(e, 0) + 1
            if "-v" in sys.argv: print(e, u, "|", por_que)
            if e in ("vivo", "fuera"): est[u] = {**{k: v for k, v in est.get(u, {}).items() if k in ("s", "im", "og")}, "e": e, "d": hoy, **VISTO.get(u, {})}
        print(h, n, flush=True)
    vivos = {u for l in por.values() for u in l}
    fich.write_text(json.dumps({u: x for u, x in est.items() if u in vivos}, ensure_ascii=False, indent=0), encoding="utf-8")
