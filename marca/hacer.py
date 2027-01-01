"""Calca los logos originales a vector (mismas formas y proporciones) y saca de ahí la cabecera y todos los iconos.
Uso: python marca/hacer.py  (necesita numpy, scipy, scikit-image, pillow y playwright)"""
import io
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import label, binary_dilation, find_objects
from skimage.measure import find_contours, approximate_polygon
from playwright.sync_api import sync_playwright
M = Path(__file__).parent; R = M.parent / "raiz"; I = M.parent / "iconos"; S = 3; ROJO, BLANCO, NEGRO = "#fc053c", "#ffffff", "#080808"

def abre(f):
    """Los originales son pequeños (862 px): se amplían antes de calcar para que las curvas salgan limpias."""
    i = Image.open(M / f).convert("RGB"); return i.resize((i.width * S, i.height * S), Image.LANCZOS)

def capas(f):
    a = np.asarray(abre(f)).astype(float); todo, blanco = a[..., 0], a[..., 1].copy()
    l, n = label(blanco > 127)                       # restos blancos de 1-3 px pegados a la barra: son ruido del recorte, no logo
    for k, s in enumerate(find_objects(l), 1):
        if s[0].stop - s[0].start < 12 or (l[s] == k).sum() < 400: blanco[s][l[s] == k] = 0
    l, n = label(a[..., 0] - a[..., 1] > 120); t = np.bincount(l.ravel()); rojo = (t[l] > 400) & (l > 0)
    return todo, blanco, np.where(binary_dilation(rojo, iterations=3), todo, 0)      # el rojo solo asoma bajo el blanco donde se tocan

def camino(campo, nivel=127, tol=1):
    d = ""
    for c in find_contours(np.pad(campo, 1), nivel):
        if len(c) < 24: continue
        c = approximate_polygon(c, tol)[:-1] - 1 + .5
        d += "M" + "L".join(f"{x:.1f} {y:.1f}" for y, x in c) + "Z"
    return d

def dibujo(todo, blanco, rojo): return f'<path fill="{ROJO}" fill-rule="evenodd" d="{camino(rojo)}"/><path fill="{BLANCO}" fill-rule="evenodd" d="{camino(blanco)}"/>'
def caja(c): ys, xs = np.where(c > 127); return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
def svg(dentro, vb, fondo=""): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f"{v:g}" for v in vb)}"><title>Heat Hills Club</title>{fondo}{dentro}</svg>'
def cuadrado(dentro, b, ancho, radio=0):
    """Logo centrado en un cuadrado negro; «ancho» es la parte del lado que ocupa su dimensión mayor."""
    w, h = b[2] - b[0], b[3] - b[1]; L = max(w, h) / ancho; x, y = b[0] - (L - w) / 2, b[1] - (L - h) / 2
    return svg(dentro, (round(x, 1), round(y, 1), round(L, 1), round(L, 1)), f'<rect x="{x:.1f}" y="{y:.1f}" width="{L:.1f}" height="{L:.1f}" rx="{L*radio:.1f}" fill="{NEGRO}"/>')

if __name__ == "__main__":
    # Cabecera: logo largo
    t, b, r = capas("heat-hills-largo-nocturno.png"); c = caja(t); I.mkdir(exist_ok=True)
    (I / "logo.svg").write_text(svg(dibujo(t, b, r), (c[0], c[1], c[2] - c[0], c[3] - c[1]))); print("largo", c)
    # Aplicación: logo corto entero
    t, b, r = capas("heat-hills-corto-nocturno.png"); c = caja(t); corto = dibujo(t, b, r); ys, xs = np.where(t > 127)
    radio = np.hypot(xs - (c[0] + c[2]) / 2, ys - (c[1] + c[3]) / 2).max() / (c[2] - c[0]); print("corto", c, "radio/ancho", round(radio, 3))
    seguro = .4 / radio * .97                        # Android garantiza un círculo del 80 %: todo el logo cabe dentro
    # Pestaña: la H con su cruz, recortada del logo corto. La barra se corta un poco pasada la cruz
    l, _ = label(b > 127); h = l == l[200 * S, 200 * S]; yy, xx = np.mgrid[:t.shape[0], :t.shape[1]]; corte = xx < 327 * S
    l2, _ = label((t > 127) & (b <= 127) & corte); cruz = l2 == l2[80 * S, 283 * S]; cerca = lambda m: binary_dilation(m, iterations=2)
    tt = t * (cerca(h) | cerca(cruz) & corte); hache = dibujo(tt, b * cerca(h), r * (cerca(cruz) & corte)); ch = caja(tt); print("H", ch)
    (R / "favicon.svg").write_text(cuadrado(hache, ch, .8, .16))
    with sync_playwright() as p:
        n = p.chromium.launch()
        def png(s, lado):
            g = n.new_page(viewport={"width": lado, "height": lado}); g.set_content(f'<style>*{{margin:0}}svg{{display:block;width:{lado}px;height:{lado}px}}</style>{s}')
            r = Image.open(io.BytesIO(g.screenshot(omit_background=True))).convert("RGBA"); g.close(); return r
        pes = {k: png(cuadrado(hache, ch, .86 if k < 40 else .8, .14), k) for k in (16, 32, 48)}
        pes[16].save(R / "favicon-16x16.png", optimize=True); pes[32].save(R / "favicon-32x32.png", optimize=True)
        pes[48].save(R / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)], append_images=[pes[16], pes[32]])
        for f, lado, an in (("apple-touch-icon.png", 180, .8), ("icon-192.png", 192, .8), ("icon-512.png", 512, .8), ("icon-512-maskable.png", 512, seguro)):
            png(cuadrado(corto, c, an), lado).convert("RGB").save(R / f, optimize=True)
        # Fidelidad: cuánto coincide el calco con el original
        for f, s in (("heat-hills-corto-nocturno.png", corto), ("heat-hills-largo-nocturno.png", dibujo(*capas("heat-hills-largo-nocturno.png")))):
            o = abre(f); g = n.new_page(viewport={"width": o.width, "height": o.height}); g.set_content(f'<style>*{{margin:0}}body{{background:{NEGRO}}}svg{{display:block}}</style><svg width="{o.width}" height="{o.height}">{s}</svg>')
            r = np.asarray(Image.open(io.BytesIO(g.screenshot())).convert("RGB")).astype(int); o = np.asarray(o).astype(int)
            for k, q in (("rojo", lambda a: (a[..., 0] > 127) & (a[..., 1] < 127)), ("blanco", lambda a: a[..., 1] > 127)): x, y = q(o), q(r); print(f, k, f"coincide {(x & y).sum() / (x | y).sum():.4f}")
