"""Busca coches nuevos en AutoScout24 y PistonHeads sin ayuda de nadie. Lo lanza GitHub cada 30 minutos.

Cada pasada lee solo unas pocas búsquedas y la siguiente sigue por donde quedó: todo se repasa cada 3 horas sin cargar a los portales.

Solo lee las páginas de modelo que robots.txt permite, se identifica, va despacio y, si un portal lo rechaza, para.
No entra en Facebook, ni en AutoScout24 por otras vías, ni insiste. Deja el resumen en busqueda.json.
"""
import json, os, re, sys, time, urllib.error, urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import anadir, mercado
from actualizar import clasifica, siniestrado
from comprobar import AGENTE, PAUSA, leer
AQUI = Path(__file__).resolve().parent; PAGINAS = 3; HORAS = .33; POR_PASADA = (9, 3); DIAS_ES = 4; TOPE_S = 2100     # búsquedas de Europa y de UK en cada pasada

class Normas:
    """robots.txt como lo define la RFC 9309: gana la regla más larga. El de Python confunde «/lst/?» con «/lst/»."""
    def __init__(self, host):
        try: t = leer(f"https://{host}/robots.txt")[2]
        except urllib.error.HTTPError as e:
            if e.code not in (404, 410): raise
            t = ""
        self.r = []; mio = previo = False
        for l in t.splitlines():
            k, _, v = l.split("#")[0].partition(":"); k = k.strip().lower(); v = v.strip()
            if k == "user-agent": mio = v == "*" or v.lower() in AGENTE.lower() or (mio and previo); previo = True
            elif k: previo = False
            if mio and k in ("allow", "disallow") and v:
                self.r.append((len(v), k == "allow", re.compile(re.escape(v.rstrip("$")).replace(r"\*", ".*") + ("$" if v.endswith("$") else ""))))
    def deja(self, url):
        p = urllib.parse.urlparse(url); q = p.path + ("?" + p.query if p.query else "")
        m = [(n, a) for n, a, x in self.r if x.match(q)]
        return max(m)[1] if m else True

class Cerrado(Exception): pass
DERECHA = set()

def datos(url, normas):
    if not normas.deja(url): raise Cerrado("robots.txt no lo permite")
    time.sleep(PAUSA)
    try: h = leer(url, 6_000_000)[2]
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429, 503): raise Cerrado(f"el portal responde {e.code}")
        raise
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
    if not m: raise ValueError("la página ha cambiado")
    return json.loads(m[1])["props"]["pageProps"]

def coche(x):
    """Un anuncio de AutoScout24 con el formato de anadir.py, o None si le falta algo."""
    v, tr, lu = x["vehicle"], x.get("tracking") or {}, x.get("location") or {}
    t = " ".join(str(y) for y in (v.get("make"), v.get("model"), v.get("modelVersionInput")) if y)
    cv = next((re.search(r"(\d+)\s*(PS|CV|ch|pk)", d.get("data", ""), re.I) for d in x.get("vehicleDetails", []) if re.search(r"\d\s*(PS|CV|ch|pk)", d.get("data", ""), re.I)), None)
    fecha = re.search(r"(\d{4})$", str(tr.get("firstRegistration") or "")); pais = "España" if lu.get("countryCode") == "ES" else anadir.PAIS.get(lu.get("countryCode"))
    num = lambda k: int(re.sub(r"\D", "", str(tr.get(k) or "")) or 0)
    if not fecha or not pais or not num("price"): return None
    f = next((re.sub(r"\.jpg/.*$", ".jpg/720x540.webp", i) for i in x.get("images") or [] if "listing-images" in i), "")
    r = dict(t=t, a=int(fecha[1]), k=num("mileage"), p=num("price"), cv=int(cv[1]) if cv else 0, c=pais, l=re.split(r",| - ", lu.get("city") or "")[0].strip().title()[:30], id=x["id"], i=f)
    if re.fullmatch(r"/angebote/[\w%.-]+", x.get("url") or "") and x["url"].endswith(x["id"]): r["u"] = "https://www.autoscout24.de" + x["url"]
    s = x.get("seller") or {}
    if s.get("type") == "Dealer" and s.get("companyName"):       # solo teléfonos de concesionarios, los que publican en el anuncio
        r["vd"] = s["companyName"][:60]
        for p in s.get("phones") or []:
            n = re.sub(r"\D", "", p.get("callTo") or re.sub(r"\(0\)", "", p.get("formattedNumber") or ""))
            if 8 <= len(n) <= 15: r.setdefault("wa" if p.get("phoneType") == "Whatsapp" else "tl", n)
    return r

def tanda(cual, turno, n):
    """Las búsquedas que tocan en este turno; con n=0, todas."""
    B = json.loads((AQUI / "busquedas.json").read_text(encoding="utf-8"))[cual]
    return B if not n else [B[(turno * n + i) % len(B)] for i in range(min(n, len(B)))]

def espana(b, normas, M):
    """Anuncios españoles del mismo modelo, repartidos por todo el listado para no quedarse solo con los baratos."""
    hoy = datetime.now(timezone.utc).date(); m = M.get(b["id"])
    if m and (hoy - datetime.fromisoformat(m["d"]).date()).days < DIAS_ES: return m["l"]
    url = re.sub(r"cy=[^&]+", "cy=E", b["url"]); p = datos(url, normas); t = p.get("numberOfPages") or 1; l = list(p.get("listings") or [])
    for n in sorted({round(1 + i * (t - 1) / 4) for i in range(1, 5)} - {1}): l += datos(url + f"&page={n}", normas).get("listings") or []
    v = {(x["a"], x["k"], x["p"], x["cv"]) for x in map(coche, l) if x and x["k"] > 1000 and x["p"] > 1500 and b["a"][0] <= x["a"] <= b["a"][1] and not anadir.MAL.search(x["t"])}
    M[b["id"]] = {"d": hoy.isoformat(), "n": p.get("numberOfResults") or 0, "l": sorted(v)}; mercado.F.write_text(json.dumps(M, separators=(",", ":")), encoding="utf-8"); return M[b["id"]]["l"]

def europa(fallos, B):
    fuera = {}; M = mercado.carga(); t0 = time.time()
    try: normas = Normas("www.autoscout24.de")
    except Exception as e: fallos.append(f"AutoScout24: {e}"); return fuera
    for b in B:
        l = []; seguido = 0; url = b["url"]
        if time.time() - t0 > TOPE_S: fallos.append("sin tiempo para todas"); break
        try:
            if b.get("ficha"):      # sin los que cuestan menos de la mitad que en España: casi siempre son averiados o falsos
                es = espana(b, normas, M)
                if len(es) >= mercado.MIN: url += f"&pricefrom={int(mercado.pct([x[2] for x in es], .1) * .45 / 500) * 500}"
            for n in range(1, PAGINAS + 1):
                p = datos(url + (f"&page={n}" if n > 1 else ""), normas); l += [y for y in map(coche, p.get("listings") or []) if y]
                if n >= (p.get("numberOfPages") or 1): break
            # El mismo listado con el filtro del portal «Rechtslenker»: esos no entran, y si ya estaban, salen
            malos = set(); total = p.get("numberOfResults") or 0; print(f"{b['id']}: {total} en Europa, {len(l)} leídos" + (f", {M[b['id']]['n']} en España" if b.get("ficha") else ""))
            for n in () if b.get("ficha") else (1, 2, 3):
                q = datos(b["url"] + "&eq=48" + (f"&page={n}" if n > 1 else ""), normas)
                if (q.get("numberOfResults") or 0) >= max(total, 1): break      # el filtro no ha hecho nada: no me fío
                malos |= {x["id"] for x in q.get("listings") or []}
                if n >= (q.get("numberOfPages") or 1): break
            DERECHA.update(malos); fuera[b["id"]] = {"completa": True, "l": list({y["id"]: y for y in l if y["id"] not in malos}.values())}
        except Cerrado as e: fallos.append(f"AutoScout24: {e}"); break
        except Exception as e:
            fallos.append(f"{b['id']}: {type(e).__name__} {str(e)[:80]}"); seguido += 1
            if len(fallos) > 12: break
    return fuera

ROMANO = re.compile(r"\b(?:evo(?:lution)?) ?(viii|vii|vi|v|ix|x|iv|iii|ii|i|[1-9]|10)\b", re.I); DIG = dict(zip("1 2 3 4 5 6 7 8 9 10".split(), "I II III IV V VI VII VIII IX X".split()))
def nombre_uk(t, anio, cv=0):
    """Nombre como los que ya hay en la web de UK, para que encuentre su precio español."""
    k = clasifica(f"{t} {anio}", uk=True)
    if not k: return None
    n, f = k[0], k[1]; m = ROMANO.search(t); s = t.lower()
    if f.startswith("Evo"):
        g = (DIG.get(m[1], m[1]) if m else "").upper(); fq = re.search(r"fq-?\s?(\d{3})", s)
        n = "Mitsubishi Lancer Evo" + (f" {g}" if g else "") + (" MR" if re.search(r"\bmr\b", s) else "") + (f" FQ-{fq[1]}" if fq else "")
    elif f == "Supra Mk4 turbo" or f == "Supra": n = "Toyota Supra Mk4 Turbo" if re.search(r"turbo|\brz\b", s) and anio >= 1993 and not re.search(r"non.?turbo", s) else "Toyota Supra Mk4 atmosférico" if anio >= 1993 else n
    elif f == "Impreza GT / STI": n = "Subaru Impreza P1" if re.search(r"\bp1\b", s) else "Subaru Impreza RB5" if "rb5" in s else "Subaru Impreza WRX STI" if "sti" in s else "Subaru Impreza Turbo"
    elif f == "Impreza WRX 2001-06": n = "Subaru Impreza WRX STI" if "sti" in s else "Subaru Impreza WRX"
    elif f == "M3 E46" and re.search(r"convertible|cabrio", s): n += " Cabrio"
    return n, f

def reino_unido(fallos, B):
    l = []
    try: normas = Normas("www.pistonheads.com")
    except Exception as e: fallos.append(f"PistonHeads: {e}"); return l
    for b in B:
        try: e = datos(b["url"], normas)["__APOLLO_STATE__"]
        except Cerrado as x: fallos.append(f"PistonHeads: {x}"); break
        except Exception as x: fallos.append(f"{b['id']}: {type(x).__name__} {str(x)[:80]}"); continue
        for k, a in e.items():
            if not k.startswith("Advert:") or a.get("isPriceOnApplication") or not a.get("price") or not a.get("year"): continue
            n = nombre_uk(a.get("headline") or "", a["year"]); d = a.get("specificationData") or {}; s = e.get((a.get("seller") or {}).get("__ref"), {})
            if not n or a["price"] < 4000 or re.search(r"\b(sold|deposit|reserved|wanted|we buy)\b", a["headline"] + " " + (a.get("shortDescription") or ""), re.I): continue
            lugar = s.get("location") or s.get("town") or s.get("county") or ""
            if isinstance(lugar, str) and "," in lugar:
                if not re.search(r"(united kingdom|england|scotland|wales|northern ireland|uk)$", lugar.strip(), re.I): continue
                lugar = re.sub(r"\s*,\s*United Kingdom$", "", lugar.strip())
            l.append(dict(n=n[0], f=n[1], m=n[0].split()[0], a=a["year"], p=int(a["price"]), mi=d.get("mileage") or None, u=a["url"], i=(a.get("fullSizeImageUrls") or [""])[0],
                          l=lugar if isinstance(lugar, str) else "", t="Automático" if "auto" in (d.get("transmissionType") or "").lower() else "", s={"Trade": "Profesional", "Private": "Particular"}.get(s.get("sellerType") or s.get("type") or "", "")))
    return l

def main():
    F = AQUI / "busqueda.json"; antes = json.loads(F.read_text(encoding="utf-8")) if F.exists() else {}; ya = datetime.now(timezone.utc)
    if not os.environ.get("AHORA") and antes.get("hora") and (ya - datetime.fromisoformat(antes["hora"])).total_seconds() < HORAS * 3600: print("Ya se buscó hace poco"); return
    todo = bool(os.environ.get("AHORA")); t = antes.get("turno", 0); n, m = (0, 0) if todo else POR_PASADA
    fallos = []; eu = europa(fallos, tanda("europa", t, n)); uk = reino_unido(fallos, tanda("uk", t, m)); r = anadir.mete(eu, DERECHA) if eu else dict(nuevos=0, retirados=0, bajadas=0, revisados=0); z = anadir.mete_uk(uk) if uk else 0
    leidos = sum(len(x["l"]) for x in eu.values()) + len(uk)
    print(f"{leidos} anuncios leídos en {len(eu)} búsquedas y PistonHeads;", r, "UK nuevos", z, "| volante a la derecha:", len(DERECHA), "| fallos:", fallos)
    dia = datetime.now(ZoneInfo("Europe/Madrid")).date().isoformat(); van = antes.get("nuevos", 0) if antes.get("dia") == dia else 0
    if leidos: F.write_text(json.dumps(dict(hora=ya.isoformat(timespec="minutes"), dia=dia, turno=t if todo else t + 1, nuevos=van + r["nuevos"] + z, retirados=r["retirados"], bajadas=r["bajadas"], leidos=leidos, fallos=fallos), ensure_ascii=False), encoding="utf-8")

if __name__ == "__main__": main()
