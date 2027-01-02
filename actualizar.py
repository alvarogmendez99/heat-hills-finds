#!/usr/bin/env python3
"""Pide a eBay los coches en venta con su foto y monta web/index.html.
Usa la API oficial de eBay (Browse). Solo necesita Python, sin instalar nada."""
import subprocess, base64, email, email.policy, html, imaplib, json, os, re, statistics, sys, unicodedata, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta
from html.parser import HTMLParser
import mercado
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PRECIO_MIN = 2500          # por debajo casi todo son piezas
DIAS_GUARDADOS = 120       # los coches de otros portales caducan a los 120 días
SITIOS = ["EBAY_DE", "EBAY_FR", "EBAY_IT", "EBAY_GB"]
REPO = os.environ.get("GITHUB_REPOSITORY", "")
PAIS = dict(DE="Alemania", AT="Austria", BE="Bélgica", CZ="Chequia", ES="España", FR="Francia", GR="Grecia", HU="Hungría",
            IT="Italia", LT="Lituania", LU="Luxemburgo", NL="Países Bajos", PL="Polonia", PT="Portugal", CH="Suiza", GB="Reino Unido", DK="Dinamarca", SE="Suecia", NO="Noruega", FI="Finlandia", EE="Estonia", LV="Letonia", SK="Eslovaquia", SI="Eslovenia")

# nombre | familia en la web | búsqueda | palabras que deben salir todas | desde | hasta | 1 si es japonés (preguntar volante)
MODELOS = [
 ("Volkswagen Golf 7 R", "Golf 7 R", "golf 7 r 300", r"golf", r"^(?!.*(variant|r[- ]?line)).*golf (7|vii)?.*\br\b", 2013, 2017, 0),
 ("Hyundai i20 N", "i20 N", "hyundai i20 n performance", r"\bi20 ?n\b", r"^(?!.*n[- ]?line).*i20 ?n", 2021, 2025, 0),
 ("Ford Fiesta ST", "Fiesta ST", "ford fiesta st 182", r"fiesta", r"^(?!.*st[- ]?line).*\bst\b", 2013, 2017, 0),
 ("Opel Astra OPC", "Astra OPC", "opel astra opc", r"astra", r"\bopc\b(?!.?line)", 2012, 2018, 0),
 ("Porsche Boxster 987 2.7", "Boxster 987", "porsche boxster 987", r"boxster", r"^(?!.*boxster s\b).*boxster", 2005, 2011, 0),
 ("Toyota GT86", "GT86", "toyota gt86", r"gt ?86", r"gt ?86", 2012, 2021, 0),
 ("Hyundai i30 N Performance", "i30 N", "hyundai i30 n performance", r"\bi30 ?n\b", r"^(?!.*n[- ]?line).*i30 ?n", 2017, 2021, 0),
 ("BMW M135i F20", "M135i F20", "bmw m135i", r"\bm ?135", r"m ?135 ?i", 2012, 2016, 0),
 ("Audi S3 8V", "Audi S3 8V", "audi s3 8v", r"\bs3\b", r"\bs3\b", 2013, 2017, 0),
 ("Mercedes A 45 AMG", "A 45 AMG", "mercedes a45 amg", r"\ba ?45\b", r"\ba ?45\b", 2013, 2018, 0),
 ("Opel Speedster 2.2", "Opel Speedster", "opel speedster", r"speedster", r"^(?!.*(turbo|kompressor)).*speedster", 2000, 2006, 0),
 ("Ford Focus ST 250 familiar", "Focus ST 250", "ford focus turnier st 250", r"focus", r"^(?!.*st[- ]?line).*(turnier|familiar|sw|wagon).*\bst\b", 2012, 2018, 0),
 ("Ford Focus ST 250", "Focus ST 250", "ford focus st 250", r"focus", r"^(?!.*(st[- ]?line|turnier|familiar|wagon)).*\bst\b.*250", 2012, 2018, 0),
 ("BMW Z4 3.0i", "BMW Z4 3.0 E85", "bmw z4 3.0i", r"\bz4\b", r"^(?!.*(coup|3[.,]0 ?si)).*3[.,]0 ?i\b", 2003, 2005, 0),
 ("Nissan 350Z", "350Z", "nissan 350z", r"\b350 ?z\b", r"^(?!.*(roadster|cabrio)).*350", 2003, 2009, 0),
 ("Nissan 350Z Roadster", "350Z", "nissan 350z roadster", r"\b350 ?z\b", r"roadster|cabrio", 2004, 2009, 0),
 ("Audi TT 1.8T quattro 225", "Audi TT 8N", "audi tt 225 quattro", r"\btt\b", r"\b225\b", 1999, 2006, 0),
 ("Abarth 595 1.4", "Abarth 595", "abarth 595", r"abarth", r"\b(595|500)\b", 2014, 2018, 0),
 ("Suzuki Jimny 1.3", "Jimny", "suzuki jimny", r"jimny", r"jimny(?!.*(ddis|diesel|1\.5))", 2004, 2016, 0),
 ("BMW Z4 2.5i", "BMW Z4 E85", "bmw z4 2.5", r"\bz4\b", r"\bz4\b.*2[ .,]5", 2003, 2008, 0),
 ("Mazda MX-5 NC 2.0", "MX-5 NC", "mazda mx-5 2.0", r"mx ?-?5", r"mx ?-?5.*2[ .,]0", 2005, 2015, 0),
 ("MINI Cooper S F56", "MINI F56 S", "mini cooper s f56", r"\bmini\b", r"cooper s\b.*(f5[56]|\b201[4-9])|(f5[56]|\b201[4-9])\b.*cooper s\b", 2014, 2019, 0),
 ("BMW 320d F30", "BMW F30 320d", "bmw 320d f30", r"\b320 ?d\b", r"\bf3[01]\b|\b201[5-8]\b", 2015, 2017, 0),
 ("BMW 318d F30", "BMW F30 318d", "bmw 318d f30", r"\b318 ?d\b", r"\bf3[01]\b|\b201[5-8]\b", 2015, 2017, 0),
 ("Volkswagen Golf 7 GTI", "Golf 7 GTI", "golf 7 gti", r"golf", r"golf (7|vii) .*gti|golf gti (7|vii|mk ?7)\b|\bgti\b.*\b201[3-7]\b|\b201[3-7]\b.*\bgti\b", 2013, 2017, 0),
 ("Toyota Celica GT-Four", "Celica turbo 4WD", "toyota celica", r"celica|st1[68]5|st205", r"gt ?four|gt ?4|4wd|turbo|sainz|st1[68]5|st205", 1986, 1999, 1),
 ("Subaru Impreza GT", "Impreza GT / STI", "subaru impreza", r"impreza", r"\bgt\b|wrx|sti|turbo|gc8|gf8", 1993, 2000, 1),
 ("Nissan Sunny GTI-R", "Sunny GTI-R", "nissan gti-r", r"sunny|pulsar|nissan", r"gti ?r\b", 1990, 1995, 1),
 ("Mitsubishi Lancer Evo VI", "Evo VI", "mitsubishi lancer evo", r"evo(lution)? ?(vi|6)\b", r".", 1999, 2001, 1),
 ("Mitsubishi Lancer Evo V", "Evo V", "", r"evo(lution)? ?(v|5)\b", r".", 1998, 1999, 1),
 ("Lancia Delta Integrale", "Delta Integrale", "lancia delta integrale", r"delta", r"integrale|hf 4wd|evoluzione", 1986, 1995, 0),
 ("Ford Escort RS Cosworth", "Escort Cosworth", "ford escort cosworth", r"escort", r"cosworth", 1992, 1996, 0),
 ("Ford Sierra Cosworth", "Sierra Cosworth", "ford sierra cosworth", r"sierra|sapphire", r"cosworth", 1986, 1993, 0),
 ("Renault 5 GT Turbo", "R5 GT Turbo", "renault 5 gt turbo", r"renault|r ?5|super ?5", r"gt ?turbo", 1985, 1991, 0),
 ("Renault Clio Williams", "Clio Williams", "renault clio williams", r"clio", r"williams", 1993, 1996, 0),
 ("Renault Clio RS 197/200", "Clio RS 197/200", "renault clio rs", r"clio", r"\b(rs|sport|r s)\b.*\b(197|200|201|203)\b|\b(197|200|201|203)\b.*\b(rs|sport)\b|clio (3|iii) (rs|r s|sport)", 2006, 2013, 0),
 ("Renault Clio RS 172/182", "Clio RS 172/182", "", r"clio", r"\b(172|182)\b|clio (2|ii) (rs|r s|sport)", 2000, 2006, 0),
 ("Peugeot 205 Rallye", "205 Rallye", "peugeot 205", r"205", r"rallye", 1988, 1994, 0),
 ("Peugeot 205 GTI", "205 GTI", "", r"205", r"\bgti\b", 1984, 1994, 0),
 ("Peugeot 106", "106 GTI / S16", "peugeot 106", r"106", r"\bgti\b|s16|rallye", 1993, 2004, 0),
 ("Peugeot 206 RC / GTI", "206 RC / GTI", "peugeot 206 rc", r"206", r"\brc\b|\bgti\b", 1999, 2007, 0),
 ("Peugeot 306 S16 / GTI-6", "306 S16 / GTI-6", "peugeot 306", r"306", r"s16|gti ?6|rallye", 1993, 2002, 0),
 ("Peugeot 405 Mi16", "405 Mi16", "peugeot 405 mi16", r"405", r"mi ?16|t16", 1987, 1996, 0),
 ("Citroën Saxo VTS", "Saxo VTS", "citroen saxo", r"saxo", r"vts|16v", 1996, 2004, 0),
 ("Citroën AX GTI", "AX GTI", "citroen ax", r"\bax\b", r"\bgti\b|sport", 1987, 1996, 0),
 ("Volkswagen Golf G60", "Golf G60", "vw golf g60", r"golf", r"g60|rallye", 1988, 1993, 0),
 ("Volkswagen Golf GTI Mk1", "Golf GTI Mk1", "vw golf gti", r"golf", r"\bgti\b.*\b(mk ?1|golf 1|i)\b|golf (1|i) gti", 1976, 1983, 0),
 ("Volkswagen Golf GTI Mk2", "Golf GTI Mk2", "golf 2 gti", r"golf", r"golf (2|ii) .*gti|golf gti (2|ii|mk ?2)\b|mk ?2.*gti|gti.*mk ?2|gti 16v", 1984, 1991, 0),
 ("Volkswagen Golf GTI Mk5", "Golf GTI Mk5", "golf 5 gti", r"golf", r"golf (5|v) .*gti|golf gti (5|v|mk ?5)\b|mk ?5.*gti|gti.*mk ?5|\bgti\b", 2004, 2008, 0),
 ("Volkswagen Golf GTI Mk6", "Golf GTI Mk6", "golf 6 gti", r"golf", r"golf (6|vi) .*gti|golf gti (6|vi|mk ?6)\b|mk ?6.*gti|gti.*mk ?6|\bgti\b", 2009, 2013, 0),
 ("Honda Civic Type R EP3", "Civic Type R EP3", "honda civic type r ep3", r"civic", r"\bep3\b", 2001, 2006, 1),
 ("Honda Integra Type R", "Integra Type R", "honda integra type r", r"integra", r"type ?r|dc2|dc5", 1995, 2006, 1),
 ("MINI Cooper S R53", "Mini Cooper S R53", "mini cooper s r53", r"\bmini\b", r"r53|(cooper s|jcw|john cooper works)\b.*\b200[2-6]\b|\b200[2-6]\b.*(cooper s|jcw|john cooper works)\b", 2002, 2006, 0),
 ("Rover Mini Cooper 1.3", "Mini clásico", "rover mini cooper", r"rover mini|mini rover", r"cooper|1 3|1300|sport ?pack", 1990, 2000, 0),
 ("BMW Z3 2.8", "Z3 6 cilindros", "bmw z3 2.8", r"\bz3\b", r"\b2 8i?\b", 1996, 2000, 0),
 ("Mazda MX-5 NA", "MX-5 NA", "mazda mx-5 na", r"mx ?5|miata", r"\bna\b|miata", 1989, 1997, 0),
 ("BMW 325i E30", "BMW E30 325i", "bmw e30 325i", r"\be30\b", r"325 ?ix?\b", 1985, 1993, 0),
 ("BMW 328i E36", "BMW E36 328i", "bmw e36 328i", r"\be36\b", r"328 ?i\b", 1995, 1999, 0),
 ("BMW 540i E39", "BMW E39 540i", "bmw e39 540i", r"\be39\b", r"540 ?i?a?\b", 1996, 2003, 0),
 ("Lotus Elise S1", "Elise S1", "lotus elise", r"elise", r".", 1996, 2000, 0),
]
# Reino Unido: solo unicornios
MODELOS_UK = [
 ("Mitsubishi Lancer Evo X", "Evo X", "mitsubishi evo x", r"evo", r"evo(lution)? ?(x|10)\b", 2007, 2016, 1),
 ("Mitsubishi Lancer Evo VII-IX", "Evo VII-IX", "mitsubishi lancer evolution", r"evo", r"evo(lution)? ?(vii|viii|ix|7|8|9)\b", 2001, 2007, 1),
 ("Mitsubishi Lancer Evo V-VI", "Evo V-VI", "", r"evo", r"evo(lution)? ?(v|vi|5|6)\b|makinen", 1998, 2001, 1),
 ("Mitsubishi Lancer Evo I-IV", "Evo I-IV", "", r"evo", r"evo(lution)? ?(i|ii|iii|iv|1|2|3|4)\b", 1992, 1998, 1),
 ("Subaru Impreza WRX / STI", "Impreza WRX 2001-06", "subaru impreza wrx sti", r"impreza|wrx", r"(wrx|sti|turbo)\b.*\b200[1-7]\b|\b200[1-7]\b.*(wrx|sti|turbo)\b|blob ?eye|hawk ?eye|bug ?eye", 2001, 2007, 1),
 ("Subaru Impreza Turbo", "Impreza GT / STI", "subaru impreza turbo", r"impreza", r"turbo|wrx|sti|\bp1\b|rb5|22b|gc8", 1992, 2000, 1),
 ("Honda S2000", "S2000", "honda s2000", r"s ?2000", r"honda|ap1|ap2", 1999, 2009, 1),
 ("Honda NSX", "NSX", "honda nsx", r"\bnsx\b", r".", 1990, 2005, 1),
 ("Honda Integra Type R DC2", "Integra Type R DC2", "honda integra type r", r"integra", r"dc2|type ?r.*\b(199\d|200[01])\b|\b(199\d|200[01])\b.*type ?r", 1995, 2001, 1),
 ("Honda Integra Type R DC5", "Integra Type R", "", r"integra", r"type ?r|dc5", 2001, 2006, 1),
 ("Toyota Supra Mk4", "Supra Mk4 turbo", "toyota supra", r"supra", r"twin ?turbo|jza80|2jz ?gte|\brz\b", 1993, 2002, 1),
 ("Toyota Supra", "Supra", "", r"supra", r"mk ?[34]|a70|a80|\b(198[6-9]|199\d)\b", 1986, 2002, 1),
 ("Toyota Celica GT-Four", "Celica turbo 4WD", "toyota celica gt4", r"celica", r"gt ?four|gt ?4|st1[68]5|st205", 1986, 1999, 1),
 ("Mazda RX-7", "RX-7", "mazda rx7", r"rx ?7", r".", 1978, 2002, 1),
 ("Nissan Skyline GT-R", "Skyline GT-R", "nissan skyline gtr", r"skyline", r"gt ?r\b", 1989, 2002, 1),
 ("Nissan Pulsar GTI-R", "Sunny GTI-R", "nissan pulsar gtir", r"pulsar|sunny", r"gti ?r\b", 1990, 1995, 1),
 ("BMW M3 E30", "M3 E30", "bmw m3 e30", r"\bm3\b", r"\be30\b|\b(198[6-9]|199[01])\b", 1986, 1991, 1),
 ("BMW M3 E36", "M3 E36", "bmw m3 e36", r"\bm3\b", r"\be36\b|\b199[2-9]\b", 1992, 1999, 1),
 ("BMW M3 E46", "M3 E46", "bmw m3 e46", r"\bm3\b", r"\be46\b|\b200[0-6]\b", 2000, 2006, 1),
 ("BMW M3 E92", "M3 E92", "bmw m3 e92", r"\bm3\b", r"\be9[023]\b|\b(200[7-9]|201[0-3])\b", 2007, 2013, 1),
 ("Lotus Exige", "Exige", "lotus exige", r"exige", r".", 2000, 2021, 1),
 ("Lotus Elise S1", "Elise S1", "lotus elise", r"elise", r"\bs1\b|series 1|\b(199[6-9]|2000)\b", 1996, 2001, 1),
 ("Lotus Elise S2", "Elise S2", "", r"elise", r".", 2001, 2011, 1),
 ("Lotus Esprit", "Esprit", "lotus esprit", r"esprit", r"lotus", 1976, 2004, 1),
 ("Lancia Delta Integrale", "Delta Integrale", "lancia delta integrale", r"delta", r"integrale", 1986, 1995, 1),
 ("Ford Sierra Cosworth", "Sierra Cosworth", "ford sierra cosworth", r"sierra|sapphire", r"cosworth", 1986, 1993, 1),
 ("Ford Escort RS Cosworth", "Escort Cosworth", "ford escort cosworth", r"escort", r"cosworth", 1992, 1996, 1),
]
MIN_UK = 4000
# Golf GTI: solo entran si son ganga
GANGA = 0.80               # como mucho, el 80 % de lo habitual en su generación
GANGA_MAX_EUR, GANGA_MAX_KM = 15000, 220000
REFERENCIA = {"Golf GTI Mk2": 10000, "Golf GTI Mk5": 6500}   # precios pedidos en dic-2026, si eBay trae menos de 5
AVISOS = [                 # letra pequeña, en alemán, francés, italiano y español (sin acentos)
 ("El precio puede depender de financiar", r"nur (bei|mit) finanzierung|precio financiado|financiando con|prezzo (valido )?(solo )?con finanziamento|prix (avec|sous reserve de) financement"),
 ("Se vende sin garantía", r"(keine|ohne|ausschluss (der|jeglicher)) (garantie|gewahrleistung|sachmangelhaftung)|sin garantia|senza garanzia|sans garantie|vendu en l etat|visto e piaciuto|gekauft wie gesehen"),
 ("Solo para exportación o profesionales", r"nur (fur )?(export|handler|gewerbe)|solo (para )?(exportacion|profesionales)|solo (per )?(export|operatori|commercianti)|(export|marchand|professionnels?) uniquement"),
 ("Puede faltar sumar el IVA o gastos", r"zzgl|\bmas iva\b|iva no incluido|\+ iva|iva esclusa|\bhors taxes\b|gastos de gestion|spese escluse|frais (de dossier|en sus)"),
 ("Piden señal o anticipo", r"anzahlung|\bsenal de\b|deposito previo|\bacompte\b|\bcaparra\b|\bacconto\b"),
 ("Faltan papeles", r"ohne (papiere|brief)|sin (papeles|documentacion)|sans (carte grise|papiers)|senza (documenti|libretto)"),
 ("Kilómetros sin garantizar", r"(kilometerstand|laufleistung|tacho).{0,25}(unbekannt|nicht garantiert|ohne gewahr)|kilometr\w+.{0,20}(non garanti|no garantizad|non certificat|non certifie)"),
 ("Motor cambiado: que conste en los papeles", r"motorumbau|motor (cambiado|swap)|engine swap|changement de moteur|motore (sostituito|swap)"),
 ("Tuvo un golpe o daños", r"unfallwagen|unfallschaden|hatte (einen )?unfall|vehicule accidente|\baccidentado\b|\bincidentat[ao]\b"),
 ("Sin inspección en vigor", r"(kein|ohne) (tuv|hu\b)|tuv (abgelaufen|fallig)|sin itv|itv caducada|sans (ct|controle technique)|ct a refaire|revisione scaduta|senza revisione"),
]
AVISOS = [(n, re.compile(r)) for n, r in AVISOS]
FUERA = re.compile(r"\b(miniatur\w*|maqueta|modellauto|modellino|diecast|scalextric|slot car|poster|prospekt|brochure|catalogo|felgen|jantes|cerchi|llantas|"
    r"despiece|para piezas|pour pieces|pieces|schlacht\w*|ausschlacht\w*|teiletrager|ersatzteil\w*|ricambi|per ricambi|"
    r"motor completo|motorblock|moteur complet|motore completo|getriebe|boite de vitesses?|cambio completo|caja de cambios|turbolader|kotflugel|stossstange|motorhaube|"
    r"rhd|eunos|rechtslenker|rechtsgestuurd|stuur rechts|volante a destra|volante a direita|volante a la dreta|right hand|volante a la derecha|volant a droite|conduite a droite|guida a destra|replica|replika|suche|cherche|cerco)\b")
ESCALA = re.compile(r"\b1\s?[:/]\s?(5|8|10|12|18|24|32|43|64|87)\b")
RALLY = re.compile(r"\b(rally|rallyauto|gruppe [an]|groupe [an]|gruppo [an]|grupo [an]|gr ?[an]|ringtool|tracktool|trackday|uberrollkafig|roll ?cage|arceau)\b")
PROYECTO = re.compile(r"\b(proyecto|projekt|projet|progetto|restaur\w+|restaurier\w+|bastler\w*|defekt|unfall\w*|epave|en panne|incidentat\w+|sin itv|ohne tuv)\b")

# Siniestrados y proyectos: no entran en ninguna de las dos ventanas
SINIESTRO = re.compile(r"\b(siniestr\w*|accidentad\w*|accidente\w*|declarado con danos|con danos|danad\w*|golpead\w*|para piezas|proyecto\w*|sin acabar|"
    r"unfallwagen|unfallschaden|unfallfahrzeug|beschadigt|totalschaden|bastler\w*|defekt|epave|vge|vei|hs|en panne|pour pieces|"
    r"incidentat\w*|sinistrat\w*|da riparare|motore fuso|schade ?auto|met schade|schadeauto|uszkodzon\w*|powypadkow\w*|bourane|havarovan\w*|"
    r"skadad|skadet|kolari\w*|avarij\w*|sists|damaged|salvage|write ?off|cat(egory)? [scdn]|spares or repairs?|non runner|project)\b")
def siniestrado(c):
    return bool(SINIESTRO.search(norm(f"{c.get('n','')} {c.get('t','')}")) or any("golpe" in x or "papeles" in x and "Faltan" in x for x in c.get("lp") or []))

# Sigue a la venta: lo dice comprobar.py. Si el portal no deja comprobarlo, el coche aguanta pocos días.
ESTADO = json.loads((AQUI / "estado.json").read_text(encoding="utf-8")) if (AQUI / "estado.json").exists() else {}
DIAS_VIVO, DIAS_SIN_COMPROBAR = 3, 5
COMPROBABLES = ("marktplaats.nl", "2dehands.be", "subito.it", "otomoto.pl", "kleinanzeigen.de", "ss.lv", "gumtree.com", "pistonheads.com", "dba.dk", "racemarket.net")
def con_foto(l):
    """Pone la foto que comprobar.py ha encontrado en el anuncio a los que no tenían."""
    for c in l:
        if not c.get("i") and ESTADO.get(c["u"], {}).get("im"): c["i"] = ESTADO[c["u"]]["im"]
    return [c for c in l if not c["n"].startswith("Tesla")]      # Tesla no: no deja margen
def vigente(c, hoy):
    x = ESTADO.get(c["u"]); hace = lambda n: (date.fromisoformat(hoy) - timedelta(days=n)).isoformat()
    if x and x["e"] == "fuera": return False
    if x and "theparking" not in c["u"] and x["d"][:10] >= hace(DIAS_VIVO): c["d"], c["z"] = x["d"][:10], 1; return True
    if x and x.get("s"):             # TheParking dice cuándo vio el anuncio por última vez en su portal
        if x["s"] < hace(DIAS_SIN_COMPROBAR): return False
        c["d"] = x["s"]; c["i"] = c.get("i") or x.get("im", ""); return True
    if any(p in c["u"] for p in COMPROBABLES): return False      # se puede comprobar y aún no está confirmado: no sale
    return (c["d"] or "") >= hace(DIAS_SIN_COMPROBAR)

def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()

LHD = re.compile(r"\b(lhd|linkslenker|linksgestuurd|left hand|volant a gauche|conduite a gauche|guida a sinistra|volante a sinistra|volante a la izquierda|volante a esquerda)\b")

FUERA_UK = re.compile(r"\b(breaking|breaker|spares|for parts|parts only|body ?shell|we buy|buy yours|engine only|gearbox only|seats|alloys|wheels only|bumper|diecast|model car|toy|poster|brochure|replica|wanted)\b")

def clasifica(titulo, uk=False):
    """Devuelve (nombre, familia, año, km, japonés) o None si no es uno de los coches buscados."""
    t = norm(titulo)
    if (FUERA_UK if uk else FUERA).search(t) or ESCALA.search(titulo): return None
    anios = [int(a) for a in re.findall(r"\b(19[789]\d|20[01]\d)\b", t)]
    for nom, familia, _, a, b, desde, hasta, jap in (MODELOS_UK if uk else MODELOS):
        if not (re.search(a, t) and re.search(b, t)): continue
        if anios and not any(desde - 1 <= x <= hasta + 1 for x in anios): continue
        if not uk and familia == "Elise S1" and not (re.search(r"\b(s1|mk ?1|serie 1|series 1)\b", t) or anios): continue
        if familia in ("Golf GTI Mk5", "Golf GTI Mk6"):   # sin generación en el título, hace falta el año
            gen = r"\b(5|v|mk ?5)\b" if familia.endswith("5") else r"\b(6|vi|mk ?6)\b"
            if not (anios or re.search(gen, t)) or re.search(r"golf (3|4|7|8|iii|iv|vii|viii)\b", t): continue
        k = re.search(r"\b(\d{1,3}[.\s]\d{3}|\d{5,6})\s?km\b", titulo.lower())
        anio = next((x for x in anios if desde - 1 <= x <= hasta + 1), None)
        return nom, familia, anio, int(re.sub(r"\D", "", k[1])) if k else None, jap
    return None

def pedir(url, datos=None, cab=None):
    with urllib.request.urlopen(urllib.request.Request(url, data=datos, headers=cab or {}), timeout=40) as f:
        return json.load(f)

def ficha(i, hoy):
    """Pasa un anuncio de eBay al formato de la web, o None."""
    img = (i.get("image") or {}).get("imageUrl", ""); url = i.get("itemWebUrl", "")
    pais = PAIS.get((i.get("itemLocation") or {}).get("country")); p = i.get("price") or i.get("currentBidPrice") or {}
    uk = pais == "Reino Unido"; r = clasifica(i.get("title", ""), uk)
    if not r or not pais or not url.startswith("https://") or p.get("currency") != ("GBP" if uk else "EUR"): return None
    precio = round(float(p.get("value", 0)))
    if precio < (MIN_UK if uk else PRECIO_MIN): return None
    nom, familia, anio, km, jap = r; t = norm(i["title"]); nota = [i["title"].strip()[:110]]
    if PROYECTO.search(t): nota.append("Proyecto o con daños")
    if "AUCTION" in i.get("buyingOptions", []): nota.append("Subasta: el precio puede subir")
    return dict(id=i["itemId"], n=nom, m=nom.split()[0], f=familia, a=anio, k=km, p=precio, o="", c=pais,
                l=(i.get("itemLocation") or {}).get("city", ""), d=(i.get("itemCreationDate") or hoy)[:10], t=". ".join(nota),
                u=url.split("?")[0], v=1 if LHD.search(t) else 0 if jap else 2, r=1 if RALLY.search(t) else 0,
                i=re.sub(r"/s-l\d+\.", "/s-l500.", img) if img.startswith("https://") else "")

def letra_pequena(texto):
    t = norm(re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", texto or "", flags=re.S | re.I))
    return [n for n, r in AVISOS if r.search(t)]

def detalle(id_, tok, sitio):
    """Lee el texto completo de un anuncio: condiciones, kilómetros y año."""
    r = pedir("https://api.ebay.com/buy/browse/v1/item/" + urllib.parse.quote(id_, safe=""), None,
              {"Authorization": "Bearer " + tok, "X-EBAY-C-MARKETPLACE-ID": sitio})
    d = {"lp": letra_pequena(" ".join([r.get("shortDescription") or "", r.get("description") or ""]))}
    for a in r.get("localizedAspects") or []:
        n = norm(str(a.get("name", ""))); num = re.sub(r"\D", "", str(a.get("value", "")))
        if re.search(r"kilomet|laufleistung|chilometr|mileage", n) and 3 <= len(num) <= 6: d["k"] = int(num)
        if re.search(r"baujahr|erstzulassung|\banno\b|\bannee\b|\bano\b|immatricol", n):
            y = re.search(r"(19[789]\d|20[01]\d)", str(a.get("value", "")))
            if y: d["a"] = int(y[1])
    return d

def solo_gangas(coches):
    """De los Golf GTI deja solo los claramente baratos, sanos y con kilómetros razonables."""
    fuera = set()
    for f in {c["f"] for c in coches if c["f"].startswith("Golf GTI")}:
        g = [c for c in coches if c["f"] == f and c["c"] != "Reino Unido"]; p = sorted(c["p"] for c in g if not c["r"])
        ref = statistics.median(p) if len(p) >= 5 else REFERENCIA.get(f)
        for c in g:
            if c["c"] == "Reino Unido": continue
            if ref: c["g"] = round(ref)
            if (not ref or c["p"] > ref * GANGA or c["p"] > GANGA_MAX_EUR or (c["k"] or 0) > GANGA_MAX_KM
                    or "Proyecto" in c["t"] or "Subasta" in c["t"]): fuera.add(c["id"])
    return [c for c in coches if c["id"] not in fuera]

def leer_ebay(cid, secreto, hoy):
    cred = base64.b64encode(f"{cid}:{secreto}".encode()).decode()
    tok = pedir("https://api.ebay.com/identity/v1/oauth2/token",
        b"grant_type=client_credentials&scope=https%3A%2F%2Fapi.ebay.com%2Foauth%2Fapi_scope",
        {"Authorization": "Basic " + cred, "Content-Type": "application/x-www-form-urlencoded"})["access_token"]
    coches, fallos, total = {}, 0, 0
    for sitio in SITIOS:
        for m in (MODELOS_UK if sitio == "EBAY_GB" else MODELOS):
            if not m[2]: continue
            total += 1
            url = "https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode({"q": m[2], "limit": 200, "sort": "newlyListed", **({"category_ids": "9801"} if sitio == "EBAY_GB" else {}),
                "filter": f"price:[{MIN_UK if sitio == 'EBAY_GB' else PRECIO_MIN}..],priceCurrency:{'GBP' if sitio == 'EBAY_GB' else 'EUR'},buyingOptions:{{FIXED_PRICE|AUCTION|BEST_OFFER|CLASSIFIED_AD}}"})
            try: r = pedir(url, None, {"Authorization": "Bearer " + tok, "X-EBAY-C-MARKETPLACE-ID": sitio})
            except (urllib.error.URLError, TimeoutError) as e:
                fallos += 1; print("Fallo", sitio, m[2], e); continue
            for i in r.get("itemSummaries", []):
                c = ficha(i, hoy)
                if c: c["_s"] = sitio; coches[c["id"]] = c
    if fallos > total / 2: sys.exit("eBay no responde: dejo la web como estaba")
    f = AQUI / "historial.json"; h = json.loads(f.read_text()) if f.exists() else {}; pedidos = 0
    lista = solo_gangas(list(coches.values()))
    for c in lista:            # el texto completo se lee una sola vez por anuncio
        d = (h.get(c["id"]) or {}).get("x"); sitio = c.pop("_s")
        if d is None and pedidos < 600:
            pedidos += 1
            try: d = detalle(c["id"], tok, sitio)
            except (urllib.error.URLError, TimeoutError) as e: print("Sin detalle", c["id"], e)
        if d is not None:
            c["_x"] = d; c["lp"] = d["lp"]; c["lpv"] = 1; c["k"] = c["k"] or d.get("k"); c["a"] = c["a"] or d.get("a")
    return solo_gangas(lista)  # otra vez, ya con los kilómetros del texto

# ---------- alertas por correo ----------
# dominio del anuncio: (país, forma de la dirección de un anuncio, dominios de sus fotos)
PORTALES = {
 "wallapop.com": ("España", r"/item/", ("wallapop.com",)),
 "milanuncios.com": ("España", r"-\d{6,}\.htm", ("milanuncios.com",)),
 "coches.net": ("España", r"-\d{6,}-", ("ccdn.es", "coches.net")),
 "kleinanzeigen.de": ("Alemania", r"/s-anzeige/", ("kleinanzeigen.de",)),
 "mobile.de": ("Alemania", r"details\.html|/auto-inserat/", ("classistatic.de", "mobile.de")),
 "autoscout24.de": ("Alemania", r"/angebote/", ("autoscout24.net",)),
 "autoscout24.es": ("España", r"/anuncios/", ("autoscout24.net",)),
 "autoscout24.fr": ("Francia", r"/offres/", ("autoscout24.net",)),
 "autoscout24.it": ("Italia", r"/annunci/", ("autoscout24.net",)),
 "autoscout24.be": ("Bélgica", r"/(offres|aanbod)/", ("autoscout24.net",)),
 "autoscout24.nl": ("Países Bajos", r"/aanbod/", ("autoscout24.net",)),
 "leboncoin.fr": ("Francia", r"/\d{8,}", ("leboncoin.fr",)),
 "lacentrale.fr": ("Francia", r"annonce-", ("lacentrale.fr",)),
 "subito.it": ("Italia", r"-\d{6,}\.htm", ("sbito.it", "subito.it")),
 "2dehands.be": ("Bélgica", r"/m\d+", ("2dehands.com", "marktplaats.com")),
 "2ememain.be": ("Bélgica", r"/m\d+", ("2dehands.com", "marktplaats.com")),
 "olx.pt": ("Portugal", r"/d/anuncio/", ("olxcdn.com",)),
 "standvirtual.com": ("Portugal", r"/carros/anuncio/", ("olxcdn.com",)),
 "automobile.it": ("Italia", r"/\d{8,}", ("automobile.it",)),
 "willhaben.at": ("Austria", r"/iad/gebrauchtwagen/.*-\d{6,}", ("willhaben.at",)),
 "nettiauto.com": ("Finlandia", r"/\d{7,}", ("nettiauto.com",)),
 "ss.lv": ("Letonia", r"/msg/", ("ss.lv", "ss.com")), "ss.com": ("Letonia", r"/msg/", ("ss.lv", "ss.com")),
 "autoplius.lt": ("Lituania", r"-\d{7,}\.html", ("autoplius.lt",)),
 "auto24.ee": ("Estonia", r"/(used|soidukid)/\d+", ("auto24.ee",)),
 "otomoto.pl": ("Polonia", r"/oferta/", ("olxcdn.com",)),
 "dba.dk": ("Dinamarca", r"/item/\d+", ("dbastatic.dk",)),
 "bilbasen.dk": ("Dinamarca", r"/\d{6,}", ("bilbasen.dk",)),
 "blocket.se": ("Suecia", r"/item/\d+", ("blocket.se", "blocketcdn.se")),
 "finn.no": ("Noruega", r"/item/\d+", ("finncdn.no",)),
 "tutti.ch": ("Suiza", r"/vi/", ("tutti.ch",)),
 "sauto.cz": ("Chequia", r"/detail/", ("sauto.cz", "sdn.cz")),
 "hasznaltauto.hu": ("Hungría", r"-\d{7,}", ("hasznaltauto.hu",)),
 "gumtree.com": ("Reino Unido", r"/p/.+/\d+", ("gumtree.com",)),
 "autotrader.co.uk": ("Reino Unido", r"/car-details/\d+", ("autotrader.co.uk",)),
 "pistonheads.com": ("Reino Unido", r"/listing/\d+", ("pistonheads.com",)),
 "carandclassic.com": ("Reino Unido", r"/(car|l)/C\d+", ("carandclassic.com",)),
 "marktplaats.nl": ("Países Bajos", r"/m\d+", ("marktplaats.com",)),
}
DIAS_CORREO = 45
CON_ID = {"mobile.de"}     # aquí el número del anuncio va en ?id=, no en la ruta

def de(host, dominio): return host == dominio or host.endswith("." + dominio)

def limpia(url):
    """Devuelve (enlace limpio, portal) si es un anuncio. Quita todo rastro personal del correo."""
    p = urllib.parse.urlsplit(url); h = (p.hostname or "").lower()
    for d, (_, forma, _) in PORTALES.items():
        if de(h, d) and re.search(forma, p.path):
            q = urllib.parse.parse_qs(p.query).get("id", [""])[0] if d in CON_ID else ""
            return f"https://{h}{p.path}" + (f"?id={q}" if q.isdigit() else ""), d
    return None

class SinSeguir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

def destino(url):
    """Los correos usan enlaces de seguimiento: mira a dónde llevan, sin abrir la página del portal."""
    for _ in range(4):
        r = limpia(url)
        if r: return r
        if not url.startswith("https://"): return None
        try: urllib.request.build_opener(SinSeguir).open(urllib.request.Request(url, method="HEAD"), timeout=15); return None
        except urllib.error.HTTPError as e:
            if e.code not in (301, 302, 303, 307, 308) or not e.headers.get("Location"): return None
            url = urllib.parse.urljoin(url, e.headers["Location"])
        except (urllib.error.URLError, TimeoutError, ValueError, OSError): return None
    return None

class Correo(HTMLParser):
    """Trocea un correo en bloques: enlace, sus fotos y el texto que lo acompaña."""
    def __init__(self):
        super().__init__(); self.b = []; self.mudo = 0; self.dentro = False
    def handle_starttag(self, tag, at):
        at = dict(at)
        if tag in ("style", "script", "title"): self.mudo += 1
        if tag == "a" and (at.get("href") or "").startswith("http"):
            self.dentro = True
            if not self.b or self.b[-1]["u"] != at["href"]: self.b.append({"u": at["href"], "i": [], "t": ""})
        if tag == "img" and self.b and self.dentro:
            self.b[-1]["i"].append(at.get("src") or ""); self.b[-1]["t"] += " " + (at.get("alt") or "")
    def handle_endtag(self, tag):
        if tag in ("style", "script", "title"): self.mudo = max(0, self.mudo - 1)
        if tag == "a": self.dentro = False
    def handle_data(self, d):
        if self.b and not self.mudo: self.b[-1]["t"] += " " + d

def libras_de(t):
    m = re.search(r"£\s?(\d{1,3}(?:,\d{3})+|\d{4,6})", t)
    return int(m[1].replace(",", "")) if m else None

def millas_de(t):
    m = re.search(r"\b(\d{1,3},\d{3}|\d{4,6}|\d{2,3}k)\s?(?:miles|mi)\b", t, re.I)
    return int(re.sub(r"\D", "", m[1])) * (1000 if m[1][-1] in "kK" else 1) if m else None

MONEDA = {"Polonia": ("PLN", r"PLN|z[łl]"), "Dinamarca": ("DKK", r"DKK|kr"), "Suecia": ("SEK", r"SEK|kr"), "Noruega": ("NOK", r"NOK|kr"),
          "Chequia": ("CZK", r"CZK|K[čc]"), "Suiza": ("CHF", r"CHF|Fr"), "Hungría": ("HUF", r"HUF|Ft")}
CAMBIOS = {"PLN": 4.25, "DKK": 7.46, "SEK": 11.0, "NOK": 11.6, "CZK": 24.5, "CHF": 0.93, "HUF": 385.0}   # por euro; se actualizan solos

def cambios_bce():
    try:
        with urllib.request.urlopen("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml", timeout=20) as f:
            CAMBIOS.update({m: float(v) for m, v in re.findall(r"currency='([A-Z]{3})' rate='([\d.]+)'", f.read().decode()) if m in CAMBIOS})
    except (OSError, ValueError): print("Sin cambios del BCE: uso los aproximados")

def precio_local(t, pais):
    """Precio en euros de un anuncio en otra moneda, y el texto original."""
    if precio_de(t): return precio_de(t), ""
    cod, r = MONEDA[pais]; n = r"\d{1,3}(?:[.\s\u00a0\u202f'’]\d{3})+|\d{4,8}"
    m = re.search(rf"(?:{r})\.?\s?({n})|({n})(?:,\d\d|,-|\.-)?\s?(?:{r})", t)
    if not m: return None, ""
    v = int(re.sub(r"\D", "", m[1] or m[2])); return round(v / CAMBIOS[cod]), f"Piden {v:,} {cod}".replace(",", ".")

def precio_de(t):
    m = re.search(r"(?:€|EUR)\s?(\d{1,3}(?:[.\s\u00a0\u202f']\d{3})+|\d{4,6})|(\d{1,3}(?:[.\s\u00a0\u202f']\d{3})+|\d{4,6})(?:,\d\d|,-)?\s?(?:€|EUR)", t)
    return int(re.sub(r"\D", "", m[1] or m[2])) if m else None

def coches_de_correo(cuerpo, hoy, resolver=destino):
    p = Correo(); p.feed(cuerpo); junto = {}
    for b in p.b:
        r = resolver(b["u"])
        if not r: continue
        j = junto.setdefault(r[0], {"d": r[1], "i": "", "t": ""}); j["t"] += " " + b["t"]
        for i in b["i"]:
            h = (urllib.parse.urlsplit(i).hostname or "").lower()
            if not j["i"] and i.startswith("https://") and any(de(h, x) for x in PORTALES[r[1]][2]): j["i"] = i
    sale = []
    for u, j in junto.items():
        t = re.sub(r"\s+", " ", html.unescape(j["t"])).strip(); uk = PORTALES[j["d"]][0] == "Reino Unido"; r = clasifica(t, uk); pais = PORTALES[j["d"]][0]; precio, orig = precio_local(t, pais) if pais in MONEDA else ((libras_de if uk else precio_de)(t), "")
        if not r or not precio or precio < (MIN_UK if uk else PRECIO_MIN): continue
        nom, familia, anio, km, jap = r
        if uk and (mi := millas_de(t)): km = round(mi * 1.609)
        nota = (orig + ". " if orig else "") + t[:110] + (". Proyecto o con daños" if PROYECTO.search(norm(t)) else "")
        sale.append(dict(id="correo:" + u, n=nom, m=nom.split()[0], f=familia, a=anio, k=km, p=precio, o="", c=PORTALES[j["d"]][0],
                         l="", d=hoy, t=nota, u=u, v=1 if LHD.search(norm(t)) else 0 if jap else 2, r=1 if RALLY.search(norm(t)) else 0, i=j["i"], lp=letra_pequena(t)))
    return sale

def leer_correo(usuario, clave, hoy, servidor="imap.gmail.com"):
    """Lee las alertas de los últimos 3 días y las suma a las guardadas en correo.json."""
    f = AQUI / "correo.json"; g = {c["u"]: c for c in json.loads(f.read_text(encoding="utf-8"))} if f.exists() else {}
    cambios_bce(); M = imaplib.IMAP4_SSL(servidor, timeout=40)
    try:
        M.login(usuario, clave); M.select("INBOX", readonly=True)
        desde = date.fromisoformat(hoy) - timedelta(days=3)
        mes = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[desde.month - 1]
        for n in M.search(None, f'(SINCE "{desde.day}-{mes}-{desde.year}")')[1][0].split()[-150:]:
            m = email.message_from_bytes(M.fetch(n, "(BODY.PEEK[])")[1][0][1], policy=email.policy.default)
            c = m.get_body(preferencelist=("html",))
            if c is None: continue
            try: nuevos = coches_de_correo(c.get_content(), hoy)
            except (LookupError, UnicodeError, ValueError): continue
            for x in nuevos: x["d"] = g.get(x["u"], x)["d"]; g[x["u"]] = x
    finally:
        try: M.logout()
        except Exception: pass
    lim = (date.fromisoformat(hoy) - timedelta(days=DIAS_CORREO)).isoformat()
    v = [c for c in g.values() if c["d"] >= lim]
    f.write_text(json.dumps(v, ensure_ascii=False, indent=0), encoding="utf-8")
    return solo_gangas([dict(c) for c in v])

# ---------- coches y fotos añadidos a mano con el formulario de GitHub ----------
def campos(cuerpo):
    p = re.split(r"^### (.+?)\s*$", cuerpo or "", flags=re.M)
    return {norm(a): "" if b.strip() == "_No response_" else b.strip() for a, b in zip(p[1::2], p[2::2])}

def de_formulario(avisos, hoy):
    """Solo cuentan los avisos del dueño del repositorio y de sus colaboradores."""
    sale = []
    for a in avisos:
        if a.get("pull_request") or a.get("author_association") not in ("OWNER", "COLLABORATOR", "MEMBER"): continue
        c = campos(a.get("body")); u = c.get("enlace del anuncio", "").split()[0:1]; u = u[0] if u else ""
        h = urllib.parse.urlsplit(u)
        if h.scheme != "https" or not h.hostname: continue
        if de(h.hostname, "facebook.com"): u = f"https://www.facebook.com{h.path}"
        num = lambda k: int(re.sub(r"\D", "", re.split(r"[,.]\d\d?$", c.get(k, "").strip())[0]) or 0) or None
        foto = re.search(r"https://(?:github\.com/user-attachments/assets/[\w-]+|user-images\.githubusercontent\.com/[\w./-]+)", c.get("foto", ""))
        n = c.get("coche", "")[:60]; r = clasifica(n, c.get("mercado") != "Europa") if n else None; anio = num("ano")
        sale.append(dict(uk=c.get("mercado") != "Europa", n=n, m=n.split()[0] if n else "", f=r[1] if r else n, a=anio, d=num("millas o kilometros"),
                         p=num("precio"), l=c.get("ciudad y pais", "")[:60], t=re.sub(r"\s+", " ", c.get("notas", ""))[:200], u=u, i=foto[0] if foto else "", dia=(a.get("created_at") or hoy)[:10]))
    return sale

def leer_formulario(tok, hoy):
    return de_formulario(pedir(f"https://api.github.com/repos/{REPO}/issues?state=open&per_page=100", None,
                               {"Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json"}), hoy)

def cambio_libra():
    """Euros por libra, del Banco Central Europeo."""
    try:
        with urllib.request.urlopen("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml", timeout=20) as f:
            return round(1 / float(re.search(rb"currency='GBP' rate='([\d.]+)'", f.read())[1]), 4), True
    except (OSError, TypeError, ValueError): return 1.15, False

def a_js(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))[1:-1].replace("<", "\\u003c").replace("\u2028", " ").replace("\u2029", " ")

def BUSQUEDA():
    """Resumen de la última búsqueda automática, para la línea de arriba de la web."""
    f = AQUI / "busqueda.json"; return f.read_text(encoding="utf-8") if f.exists() else "null"

ALIAS = {"Focus ST": "Focus ST 250", "M135i": "M135i F20", "MINI F56": "MINI F56 S", "MINI R53": "Mini Cooper S R53", "Speedster": "Opel Speedster", "Celica GT-Four": "Celica turbo 4WD", "Impreza WRX 2001-07": "Impreza WRX 2001-06"}
def familia(c):
    """Las búsquedas automáticas llamaban a algunas familias de otra forma y se quedaban sin sus datos."""
    c["f"] = ALIAS.get(c["f"], c["f"])
    c["m"] = "Land Rover" if c["n"].startswith(("Range Rover", "Land Rover")) else "Alfa Romeo" if c["n"].startswith("Alfa Romeo") else c["m"]
    if c["f"] == "Clio RS": c["f"] = "Clio RS 197/200" if re.search(r"197|200", c["n"]) else "Clio RS 172/182"

FICHAS = {b["f"]: {**b["ficha"], "id": b["id"]} for b in json.loads((AQUI / "busquedas.json").read_text(encoding="utf-8"))["europa"] if b.get("ficha")}
def sin_gangas(t):
    """Mientras no haya gangas guardadas, la pestaña no sale."""
    f = AQUI / "gangas.json"; return t if f.exists() and len(f.read_text(encoding="utf-8")) > 5 else t.replace('<a href="gangas.html">Gangas</a>', "")
def plantilla():
    """plantilla.html con los datos de los modelos que solo están en busquedas.json."""
    t = sin_gangas((AQUI / "plantilla.html").read_text(encoding="utf-8")); j = lambda k: "".join(f"{json.dumps(f, ensure_ascii=False)}:{json.dumps(x[k], ensure_ascii=False)}," for f, x in FICHAS.items())
    for a, b in (("const NUEVO={", j("nuevo")), ("const CO2={", j("tipo")), ("const MOT={", j("mot")), ("const IVT={", j("iv"))): assert t.count(a) == 1, a; t = t.replace(a, a + b)
    return t.replace("new Set([/*DIESEL*/])", "new Set(" + json.dumps([f for f, x in FICHAS.items() if x["die"]], ensure_ascii=False) + ")").replace("new Set([/*ELECTRICO*/])", "new Set(" + json.dumps([f for f, x in FICHAS.items() if x["ele"]], ensure_ascii=False) + ")")

def precios(todos):
    """Pone a cada coche de esos modelos su precio de venta en España (es) y lo que cuestan los parecidos en Europa (g)."""
    M = mercado.carga(); eu = {}
    for c in todos:
        if c["f"] in FICHAS: eu.setdefault(c["f"], []).append([c["a"], c["k"], c["p"], int((re.match(r"(\d+) CV", c["t"]) or [0, 0])[1])])
    for c in todos:
        if c["f"] not in FICHAS: continue
        cv = int((re.match(r"(\d+) CV", c["t"]) or [0, 0])[1]); v = mercado.parecidos((M.get(FICHAS[c["f"]]["id"]) or {}).get("l", []), c["a"], c["k"], cv)
        if v: c["es"] = [round(mercado.pct(v, .25)), round(mercado.pct(v, .5)), len(v)]
        if v and c["p"] < .55 * c["es"][0] and "sospechos" not in c["t"]: c["t"] += ". Precio sospechoso: piden poco más de la mitad que en España o menos. Suele haber una avería, un golpe o una estafa detrás"
        v = mercado.parecidos(eu[c["f"]], c["a"], c["k"], cv)
        if v: c["g"] = round(mercado.pct(v, .5))

GANGAS = []; MOTOS = []
def estilos_arriba(s):
    """Sube a la cabecera todos los estilos, en su orden: si no, la página se ve en blanco hasta que llegan los oscuros, que van los últimos."""
    trozos = re.split(r"(<script\b.*?</script>)", s, flags=re.S); est = []
    def coge(m): est.append(m[1]); return ""
    for i in range(0, len(trozos), 2): trozos[i] = re.sub(r"<style>(.*?)</style>", coge, trozos[i], flags=re.S)
    s = "".join(trozos); assert s.count("</head>") >= 1 and est
    return s.replace("</head>", "<style>" + "\n".join(est) + "</style>\n</head>", 1)
def montar_otras(hoy):
    """gangas.html y motos.html: la misma página que Europa con lo que encuentran gangas.py y motos.py."""
    lim = (date.fromisoformat(hoy) - timedelta(days=12)).isoformat(); fuera = json.loads((AQUI / "descartados.json").read_text(encoding="utf-8")); lee = lambda n: json.loads((AQUI / n).read_text(encoding="utf-8")) if (AQUI / n).exists() else []
    for v, n in ((GANGAS, "gangas.json"), (MOTOS, "motos.json")):
        v[:] = [{k: x for k, x in c.items() if k not in ("gr", "id", "h", "no", "rt", "q")} for c in con_foto(lee(n)) if not any(x in c["u"] for x in fuera) and c["d"] >= lim and (ESTADO.get(c["u"]) or {}).get("e") != "fuera"]
    for c in GANGAS:
        for k in ("n", "f"): c[k] = re.sub(r"\b(\d{3}) (\1\w+)", r"\2", c[k])
        c["t"] = c["t"].replace("averiado. no dice", "averiado, no dice")
    i = AQUI / "gangas_info.json"; (AQUI / "web").mkdir(exist_ok=True)
    comun = [('<a href="./" aria-current="page">', '<a href="./">'), ("He analizado @@ANALIZADOS@@ coches de @@FAMILIASN@@ modelos. ", ""), ("@@HOY@@", hoy), ("E={...BASE,ord:E.ord}", "E={...BASE,ord:E.ord}")]
    if GANGAS:
        t = plantilla()
        for a, b in comun + [('<a href="gangas.html">', '<a href="gangas.html" aria-current="page">'), ('n[0].toggleAttribute("aria-current",!b)', 'n[2].toggleAttribute("aria-current",!b)'),
                 ("<title>Heat Hills Club | Finds</title>", "<title>Heat Hills Club | Gangas</title>"), ('content="Heat Hills Club | Finds"', 'content="Heat Hills Club | Gangas"'), ('heat-hills-finds/">', 'heat-hills-finds/gangas.html">'),
                 ('lee("radar-orden","v")', 'lee("gangas-orden","f")'), ('pon("radar-orden",E.ord)', 'pon("gangas-orden",E.ord)'),
                 # Corrientes: 1.500 € limpios como poco, 30.000 € en total como mucho y hasta 40.000 € si deja el 40 %
                 ("(c.V.r>=.5||c.of)", "c.V.m>=1500&&(c.V.inv<=3e4||c.V.inv<=4e4&&c.V.r>=40)"), ("${nb===1?\"1 deja\":nb+\" dejan\"} beneficio al precio que piden.", "Cualquier marca y modelo, si deja 1.500 € limpios o más."),
                 ("@@DATOS@@", a_js(GANGAS)), ("@@BUSQUEDA@@", i.read_text(encoding="utf-8") if i.exists() else "null")]:
            assert t.count(a) >= 1 or a == comun[1][0], a; t = t.replace(a, b)
        (AQUI / "web" / "gangas.html").write_text(t, encoding="utf-8")
    if MOTOS:
        t = plantilla()
        for a, b in comun + [('<a href="uk.html">', '<a href="uk.html" aria-current="page">'), ('n[0].toggleAttribute("aria-current",!b)', 'n[1].toggleAttribute("aria-current",!b)'),
                 ("<title>Heat Hills Club | Finds</title>", "<title>Heat Hills Club | Motos UK</title>"), ('content="Heat Hills Club | Finds"', 'content="Heat Hills Club | Motos UK"'), ('heat-hills-finds/">', 'heat-hills-finds/motos.html">'),
                 ('lee("radar-orden","v")', 'lee("motos-orden","f")'), ('pon("radar-orden",E.ord)', 'pon("motos-orden",E.ord)'), ('<div id="bus"><div class="in">', '<div id="bus"><div class="in">' + SELECTOR.replace('href="motos.html"', 'href="motos.html" aria-current="page"')),
                 # Casi ninguna deja dinero: se enseñan todas, con lo que se gana o se pierde
                 ('const vale=c=>!!(c.p&&c.V&&', 'const vale=c=>!!(c.p&&c.V)||!!(c.p&&c.V&&'), ("nb=l.filter(c=>!c.of&&vale(c)).length", "nb=l.filter(c=>c.V&&c.V.r>=.5).length"), ("for(const c of COCHES)if(c.V&&c.V.r<.5){", "for(const c of [])if(c.V){"),
                 ('${l.length-nn>nb?` Después, ${l.length-nb-nn} que salen si consigues la rebaja que pone.`:""}', '${nb<l.length?" El resto pierde: al abrir «Cuentas y análisis» ves hasta cuánto pagar.":""}'),
                 ('"1 coche":`${l.length} coches`', '"1 moto":`${l.length} motos`'), ("Este coche ya no está", "Esta moto ya no está"), ("Ver todos los coches", "Ver todas las motos"), ("sobre todo lo que pones.`", "sobre todo lo que pones. Cuento con traer varias en una furgoneta.`"),
                 ("@@DATOS@@", a_js(MOTOS)), ("@@BUSQUEDA@@", "null")]:
            assert t.count(a) >= 1 or a == comun[1][0], a; t = t.replace(a, b)
        (AQUI / "web" / "motos.html").write_text(t, encoding="utf-8")
    print(f"Gangas: {len(GANGAS)} coches | Motos de UK: {len(MOTOS)}")
SELECTOR = '<nav class="cm" aria-label="Coches o motos"><a href="uk.html">Coches</a><a href="motos.html">Motos</a></nav><style>.cm{display:flex!important;flex:0 0 100%;gap:8px;margin:0 0 14px!important;padding:0!important;border:0!important}.cm a{flex:1;max-width:200px;text-align:center;padding:12px;border:1px solid #3a3a3f;border-radius:8px;color:#fff;text-decoration:none;font-weight:750;font-style:italic;text-transform:uppercase}.cm a[aria-current]{background:#f8f020;border-color:#f8f020;color:#0c0c0c}</style>'

EUROPA = []   # lo que sale en Europa, para la ficha del garage

def montar_uk(coches, mano, hoy):
    v = {c["u"]: c for c in con_foto(json.loads((AQUI / "guardados_uk.json").read_text(encoding="utf-8")))
         if c["d"] >= (date.fromisoformat(hoy) - timedelta(days=DIAS_GUARDADOS)).isoformat() or ESTADO.get(c["u"], {}).get("e") == "vivo"}
    for c in coches:
        v[c["u"]] = {**{k: c.get(k, "") for k in "nmfapltui"}, "d": c["d"], "mi": round(c["k"] / 1.609) if c["k"] else None, "s": "", "w": c.get("w", 0)}
    for x in mano:
        if x["u"] in v: v[x["u"]]["i"] = x["i"] or v[x["u"]]["i"]
        elif x["uk"] and x["n"]:
            v[x["u"]] = {**{k: x[k] for k in "nmfapltui"}, "d": x["dia"], "mi": x["d"], "s": "Añadido a mano"}
    v = {u: c for u, c in v.items() if not siniestrado(c) and vigente(c, hoy)}
    t = plantilla(); fx, real = cambio_libra()
    cab = t[:t.index('<div id="bus">')].replace('<a href="./" aria-current="page">', '<a href="./">').replace('<a href="uk.html">', '<a href="uk.html" aria-current="page">')
    cab = cab.replace("<title>Heat Hills Club | Finds</title>", "<title>Heat Hills Club | Finds UK</title>").replace("en la Europa continental", "en Reino Unido")
    for a, b in (('content="Heat Hills Club | Finds"', 'content="Heat Hills Club | Finds UK"'), ("Clásicos, JDM y coches de rally en venta en Europa, con lo que cuesta traerlos y el margen que dejan.", "Unicornios en venta en Reino Unido: Evo, Impreza, S2000, NSX, Supra, M3, Lotus y similares."),
                 ('heat-hills-finds/">', 'heat-hills-finds/uk.html">')):
        assert a in cab, a; cab = cab.replace(a, b)
    est = "\n".join(re.findall(r"<style>.*?</style>", t[t.index('<main'):], re.S))
    s = (AQUI / "plantilla_uk.html").read_text(encoding="utf-8")
    for a, b in {"@@CABEZA@@": cab, **({'<div id="bus"><div class="in">': '<div id="bus"><div class="in">' + SELECTOR.replace('href="uk.html"', 'href="uk.html" aria-current="page"')} if MOTOS else {}), "@@ESTILOS@@": est, "@@MOT@@": re.search(r"^const MOT=.*$", t, re.M)[0], "@@FECHA@@": "/".join(hoy.split("-")[::-1]), "@@ANIO@@": hoy[:4],
                 "@@MOTOR@@": t[t.index("const NUEVO="):t.index("const MOT=")] + re.search(r"^const PAP=.*$", t, re.M)[0] + "\n" + re.search(r"^const ran=.*?;$", t, re.M)[0] + "\n" + t[t.index("const suma="):t.index("const BAN=")],
                 "@@BUSQUEDA@@": BUSQUEDA(), "@@CAMBIOT@@": f"{fx:.2f}".replace(".", ","), "@@CAMBION@@": ", del Banco Central Europeo" if real else ", aproximado", "@@CAMBIO@@": str(fx), "@@DATOS@@": a_js(list(v.values()))}.items():
        s = s.replace(a, b)
    (AQUI / "web" / "uk.html").write_text(s, encoding="utf-8")
    g = sin_gangas((AQUI / "plantilla_garaje.html").read_text(encoding="utf-8"))
    g = g.replace("@@ICONO@@", re.search(r'<link rel="icon".*?<meta name="apple-mobile-web-app-title"[^>]*>', t, re.S)[0])
    # El garage hace las mismas cuentas que las fichas: el código sale de plantilla.html
    corte = lambda a, b: t[t.index(a):t.index(b)]
    motor, k = re.subn(r'^\{let v=0;try\{v=\+localStorage.*\n', "", corte("const NUEVO=", "const MOT="), flags=re.M); assert k == 1
    motor += re.search(r"^const MOT=.*$", t, re.M)[0] + "\n" + re.search(r"^const NOTA=.*$", s, re.M)[0] + "\n" + corte("const PAP=", "const BAN=") + corte("const CL=", "const proy=")
    for a, b in {"@@MOTOR@@": motor, "@@HOY@@": hoy, "@@CAMBIO@@": str(fx)}.items(): assert a in g, a; g = g.replace(a, b)
    # Todos los coches conocidos, también los retirados (x), para que un coche guardado no pierda su ficha
    lin = lambda c, uk, x: {**{k: c[k] for k in ("n", "f", "a", "p", "c", "t", "u", "v", "r", "j", "lp", "g", "lpv", "es", "i", "fi", "av", "mt", "cc", "er") if c.get(k)}, "k": c.get("mi") if uk else c.get("k"), **({"uk": 1} if uk else {}), **({"x": 1} if x else {})}
    eu = {c["u"]: c for c in con_foto(json.loads((AQUI / "guardados.json").read_text(encoding="utf-8")))}; act = {c["u"]: c for c in EUROPA}
    datos = [lin(c, 0, 0) for c in act.values()] + [lin(c, 0, 1) for u, c in eu.items() if u not in act and not siniestrado(c)]
    hay = {c["u"] for c in datos}; datos += [lin(c, 0, 0) for c in GANGAS + MOTOS if c["u"] not in hay]
    datos += [lin(c, 1, 0) for c in v.values()] + [lin(c, 1, 1) for c in con_foto(json.loads((AQUI / "guardados_uk.json").read_text(encoding="utf-8"))) if c["u"] not in v]
    (AQUI / "web" / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (AQUI / "web" / "garaje.html").write_text(g, encoding="utf-8"); (AQUI / "web" / "garaje.js").write_bytes((AQUI / "garaje.js").read_bytes()); (AQUI / "web" / "noche.webp").write_bytes((AQUI / "noche.webp").read_bytes())
    if (AQUI / "muestra.html").exists(): (AQUI / "web" / "muestra.html").write_bytes((AQUI / "muestra.html").read_bytes())
    if (AQUI / "portada.png").exists(): (AQUI / "web" / "portada.png").write_bytes((AQUI / "portada.png").read_bytes())
    print(f"Reino Unido: {len(v)} coches, {sum(1 for c in v.values() if c['i'])} con foto")

def con_historial(coches, hoy):
    """Recuerda el primer precio de cada anuncio para avisar de bajadas y novedades."""
    f = AQUI / "historial.json"; h = json.loads(f.read_text()) if f.exists() else {}; primera = not h
    for c in coches:
        k = c.pop("id"); v = h.setdefault(k, {"d": hoy, "p": c["p"]}); v["u"] = hoy
        x = c.pop("_x", None)
        if x is not None: v["x"] = x
        if c["p"] < v["p"] and "Subasta" not in c["t"]: c["t"] += f". Bajó de {v['p']:,} €".replace(",", ".")
        if not primera and v["d"] >= (date.fromisoformat(hoy) - timedelta(days=3)).isoformat(): c["w"] = 1
    lim = (date.fromisoformat(hoy) - timedelta(days=180)).isoformat()
    f.write_text(json.dumps({k: v for k, v in h.items() if v["u"] >= lim}, indent=0, sort_keys=True))
    return coches

def montar(coches, hoy, mano=()):
    lim = (date.fromisoformat(hoy) - timedelta(days=DIAS_GUARDADOS)).isoformat()
    viejos = [c for c in con_foto(json.loads((AQUI / "guardados.json").read_text(encoding="utf-8"))) if (c["d"] or "2026-12-31") >= lim or ESTADO.get(c["u"], {}).get("e") == "vivo"]
    foto = {c["u"]: c for c in coches}; viejos = [c for c in viejos if c["u"] not in foto]
    todos = [c for c in coches + viejos if c["c"] != "España" and not siniestrado(c) and vigente(c, hoy)]; ya = {c["u"]: c for c in todos}
    for x in mano:
        if x["u"] in ya: ya[x["u"]]["i"] = x["i"] or ya[x["u"]].get("i", "")
        elif not x["uk"] and x["n"] and x["p"]:
            pais = next((p for p in PAIS.values() if norm(p) in norm(x["l"])), "España")
            todos.append(dict(n=x["n"], m=x["m"], f=x["f"], a=x["a"], k=x["d"], p=x["p"], o="", c=pais, l=x["l"], d=x["dia"], t=x["t"], u=x["u"], v=0, r=0, i=x["i"]))
    fuera = json.loads((AQUI / "descartados.json").read_text(encoding="utf-8")); todos = [c for c in todos if not any(x in c["u"] for x in fuera)]
    for c in todos: familia(c)
    precios(todos); EUROPA[:] = todos
    # De los modelos corrientes solo viajan al móvil los que pueden dejar algo, aunque sea negociando; el resto se ha mirado igual
    sale = [c for c in todos if c["f"] not in FICHAS or c.get("es") and c["p"] * .85 + 800 + FICHAS[c["f"]]["mot"][6] < (c["es"][0] + c["es"][1]) * .45]
    js = a_js(sale); print(f"{len(todos)} analizados, {len(sale)} en la página, {sum(1 for c in todos if c.get('es'))} con precio español automático")
    t = plantilla().replace("@@ANALIZADOS@@", str(len(todos))).replace("@@FAMILIASN@@", str(len({c["f"] for c in todos}))).replace("@@HOY@@", hoy).replace("@@DATOS@@", js).replace("@@BUSQUEDA@@", BUSQUEDA())
    (AQUI / "web").mkdir(exist_ok=True); (AQUI / "web" / "index.html").write_text(t, encoding="utf-8")
    print(f"{len(coches)} coches nuevos, {sum(1 for c in coches if c.get('i'))} con foto, {len(viejos)} guardados de otros portales")

if __name__ == "__main__":
    hoy = date.today().isoformat(); cid, sec = os.environ.get("EBAY_ID"), os.environ.get("EBAY_SECRET")
    mail, clave = os.environ.get("CORREO"), os.environ.get("CORREO_CLAVE"); nuevos = []
    if not (cid and sec or mail and clave): print("Sin claves de eBay ni de correo: monto la web solo con los guardados")
    if cid and sec:
        try: nuevos += leer_ebay(cid.strip(), sec.strip(), hoy)
        except urllib.error.HTTPError as e: sys.exit(f"eBay ha rechazado las claves ({e.code}). Revisa que sean las de Production")
    if mail and clave:
        try: nuevos += leer_correo(mail.strip(), clave.replace(" ", ""), hoy)
        except imaplib.IMAP4.error: sys.exit("El correo ha rechazado la clave. Tiene que ser una contraseña de aplicación")
    nuevos = con_historial(nuevos, hoy) if nuevos else []; mano = []
    if REPO and os.environ.get("GITHUB_TOKEN"):
        try: mano = leer_formulario(os.environ["GITHUB_TOKEN"], hoy)
        except (urllib.error.URLError, TimeoutError) as e: print("No he podido leer el formulario:", e)
    montar([c for c in nuevos if c["c"] != "Reino Unido"], hoy, mano)
    montar_otras(hoy)
    montar_uk([c for c in nuevos if c["c"] == "Reino Unido"], mano, hoy)
    # Una página por coche para compartir con miniatura; si falla, la web sale igual
    try: print(subprocess.run(["node", str(AQUI / "compartir.mjs")], capture_output=True, text=True, timeout=180, check=True).stdout.strip())
    except subprocess.CalledProcessError as e: print("Sin fichas para compartir:", e.stderr[-600:])
    except Exception as e: print("Sin fichas para compartir:", e)
    # Safari guarda la página unos minutos: cada página lleva su versión y, si hay otra más nueva, se recarga una vez
    import shutil; shutil.copytree(AQUI / "iconos", AQUI / "web" / "iconos", dirs_exist_ok=True); shutil.copytree(AQUI / "raiz", AQUI / "web", dirs_exist_ok=True)
    import time; ver = str(int(time.time())); (AQUI / "web" / "version.txt").write_text(ver)
    for p in ("index.html", "uk.html", *(["gangas.html"] if GANGAS else []), *(["motos.html"] if MOTOS else []), "garaje.html"):
        f = AQUI / "web" / p; s = estilos_arriba(f.read_text(encoding="utf-8")); i = s.rindex("</body>")
        f.write_text(s[:i] + '<script>{const nueva=()=>fetch("version.txt",{cache:"no-store"}).then(r=>r.ok?r.text():"").then(v=>{const q=new URLSearchParams(location.search);if(+v>' + ver + '&&!q.has("code")&&!q.has("error")&&q.get("v")!==v){q.set("v",v);location.replace(location.pathname+"?"+q+location.hash)}}).catch(()=>{});nueva();let ido=0;if(matchMedia("(display-mode:standalone)").matches||navigator.standalone)document.addEventListener("visibilitychange",()=>{if(document.hidden)ido=Date.now();else if(ido&&Date.now()-ido>18e5&&!/garaje/.test(location.pathname))nueva()})}</script>\n' + s[i:], encoding="utf-8")
