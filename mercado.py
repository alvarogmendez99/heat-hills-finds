"""Precio de venta en España, calculado con anuncios españoles parecidos. Lo usan buscar.py, anadir.py y actualizar.py.

mercado.json guarda por búsqueda {"d": día, "l": [[año, km, precio, CV], ...]}; buscar.py lo renueva cada pocos días.
"""
import json
from pathlib import Path
F = Path(__file__).resolve().parent / "mercado.json"; MIN = 5

def carga(): return json.loads(F.read_text(encoding="utf-8")) if F.exists() else {}

def pct(v, q):
    v = sorted(v); i = (len(v) - 1) * q; a = int(i); return v[a] + (v[min(a + 1, len(v) - 1)] - v[a]) * (i - a)

def parecidos(l, a, k, cv=0):
    """Precios de anuncios del mismo año más o menos, con kilómetros y potencia cercanos. Lista vacía si hay pocos."""
    for da, dk in ((1, .3), (1, .5), (2, .5)):
        m = max(20000, k * dk); v = [x[2] for x in l if abs(x[0] - a) <= da and abs(x[1] - k) <= m and (not cv or not x[3] or abs(x[3] - cv) <= cv * .12)]
        if len(v) >= MIN: return v
    return []
