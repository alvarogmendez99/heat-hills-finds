"""Dibuja web/c/<id>.jpg: la tarjeta con foto, kilómetros, precio y beneficio que enseña WhatsApp al compartir un coche."""
import asyncio, json, os, time
from pathlib import Path
from playwright.async_api import async_playwright
AQUI = Path(__file__).parent; F = json.loads((AQUI / ".tarjetas.json").read_text(encoding="utf-8")); SOLO = os.environ.get("SOLO", ""); VER = str(int(time.time()))
if SOLO: F = [f for f in F if f["id"] in SOLO.split(",")]
HTML = """<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Alfa+Slab+One&family=Barlow+Semi+Condensed:wght@500;700&family=Share+Tech+Mono&display=block"><style>
*{box-sizing:border-box;margin:0}body{width:1200px;height:900px;background:#0c0c0c;color:#fff;font:500 44px/1.1 "Barlow Semi Condensed",Arial Narrow,Arial,sans-serif;overflow:hidden;position:relative}
#f{position:absolute;inset:0 0 auto;height:500px;background:repeating-linear-gradient(135deg,#0c0c0c 0 26px,#3a3a3e 26px 29px)}#f img{width:100%;height:100%;object-fit:cover;object-position:50% 54%;display:block}#f.v{background:#0c0c0c;overflow:hidden}#f.v img{position:absolute;inset:0}#f.v .fon{filter:blur(28px) brightness(.5);transform:scale(1.15)}#f.v .ent{object-fit:contain;object-position:50% 50%}
#b{position:absolute;right:36px;top:34px;width:236px;height:236px;border-radius:50%;background:#d6003c;display:grid;place-content:center;text-align:center;transform:rotate(-7deg);font-size:33px;font-weight:700}#b b{font:400 72px/1 "Alfa Slab One",serif;display:block}#b.no{background:#3a3a3e}
#t{position:absolute;left:44px;right:44px;top:454px}#m{display:inline-block;background:#0c0c0c;padding:12px 20px 0;margin-left:-20px;font:400 46px/1 "Alfa Slab One",serif;color:#f4ee00;text-transform:uppercase}
#n{font:400 96px/1 "Alfa Slab One",serif;color:#f4ee00;text-transform:uppercase;white-space:nowrap;transform-origin:0 50%;width:max-content}
#k{display:flex;align-items:center;gap:30px;margin-top:16px;white-space:nowrap}#k i{font:400 47px/1 "Share Tech Mono",monospace;text-transform:uppercase;background:#d6003c;padding:13px 22px 13px 44px;margin-left:-44px;transform:rotate(-1.500deg)}#k b{font:400 66px/1 "Alfa Slab One",serif}
#l{margin-top:12px;color:#c9c9ce;font-size:38px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#c{position:absolute;left:0;right:0;bottom:0;height:146px;border-top:5px solid #fff;display:grid;grid-template-columns:1fr 1fr 1.18fr;align-items:stretch}#c div{padding:12px 0 0 44px;font-size:37px;color:#c9c9ce}#c b{display:block;color:#fff;font-size:68px;line-height:1.08;font-weight:700;white-space:nowrap}
#c .q{background:#f4ee00;color:#0c0c0c;padding-left:34px}#c .q b{color:#0c0c0c;font-size:76px}#c .q.no{background:#d6003c;color:#fff}#c .q.no b{color:#fff}#c .una{grid-column:1/-1;font-size:46px;padding-top:42px}#c .avi{grid-column:1/-1;background:#d6003c;color:#fff;font-weight:700}
#s{position:absolute;left:36px;top:34px;background:#f4ee00;color:#0c0c0c;font-weight:700;font-size:46px;padding:14px 22px}[hidden]{display:none!important}
</style><div id="f"></div><div id="b"></div><div id="s" hidden>Precio sospechoso</div><div id="t"><div id="m"></div><div id="n"></div><div id="k"><i></i><b></b></div><div id="l"></div></div><div id="c"></div>"""
PINTA = """async f=>{const $=i=>document.getElementById(i),e=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])),V=f.V,mil=n=>String(Math.abs(n)).replace(/\\B(?=(\\d{3})+$)/g,'.');
$('f').innerHTML='';$('f').className='';let ok=0;if(f.i){const i=new Image();i.referrerPolicy='no-referrer';ok=await new Promise(r=>{i.onload=()=>r(i.naturalWidth>90?1:0);i.onerror=()=>r(0);setTimeout(()=>r(0),9000);i.src=f.i});$('f').className='';if(ok){if(i.naturalHeight>i.naturalWidth*1.05){const x=i.cloneNode();x.className='fon';i.className='ent';$('f').className='v';$('f').append(x)}$('f').append(i)}}
$('s').hidden=!f.s;$('m').textContent=f.m;$('n').textContent=f.n;$('n').style.transform='';$('n').style.fontSize='96px';const w=$('n').offsetWidth;if(w>1112)$('n').style.fontSize=Math.max(50,96*1112/w)+'px';
$('k').children[0].textContent=(f.a?f.a+' · ':'')+f.k;$('k').children[1].textContent=f.p;$('l').textContent=f.l+' · '+f.por;
const g=V&&V.r>=1;$('b').hidden=!V;$('b').className=g?'':'no';$('b').innerHTML=V?`<b>${V.r>=0?'+':'−'}${Math.abs(V.r)}%</b>${g?'beneficio':V.r<0?'pierdes':'justo'}`:'';
$('c').innerHTML=V?`<div>Te cuesta<b>${V.c} €</b></div><div>Se vende<b>${V.v} €</b></div><div class="q${V.m<0&&!f.of?' no':''}">${f.of?'Para ganar, ofrece':V.m<0?'Pierdes':'Te queda neto'}<b>${f.of?e(f.of):(V.m<0?'−':'+')+mil(V.m)+' €'}</b></div>`:'<div class="una">Sin precios en España para calcular el beneficio</div>';await document.fonts.ready;return ok}"""
async def main():
    t0 = time.time(); cola = asyncio.Queue(); hechas = [0, 0]
    for f in F: cola.put_nowait(f)
    async with async_playwright() as p:
        try: nav = await p.chromium.launch(channel="chrome")
        except Exception: nav = await p.chromium.launch()
        async def obrero():
            g = await nav.new_page(viewport={"width": 1200, "height": 900}); await g.set_content(HTML, wait_until="load", timeout=30000)
            while not cola.empty() and time.time() - t0 < 420:
                f = cola.get_nowait(); h = AQUI / "web" / "c" / f"{f['id']}.html"
                try:
                    ok = await g.evaluate(PINTA, f); hechas[1] += ok; await g.screenshot(path=str(h.with_suffix(".jpg")), type="jpeg", quality=80)
                    s = h.read_text(encoding="utf-8"); a = s.index('<meta property="og:image" content="'); b = s.index(">", a) + 1; url = f"https://alvarogmendez99.github.io/heat-hills-finds/c/{f['id']}.jpg?v={VER}"
                    h.write_text(s[:a] + f'<meta property="og:image" content="{url}"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="900">' + s[b:], encoding="utf-8"); hechas[0] += 1
                except Exception as x: print("Sin tarjeta", f["id"], str(x)[:120])
        await asyncio.gather(*[obrero() for _ in range(8)]); await nav.close()
    print(f"{hechas[0]} de {len(F)} tarjetas, {hechas[1]} con foto, en {time.time() - t0:.0f} s")
asyncio.run(main())
