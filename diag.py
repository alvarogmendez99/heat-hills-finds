import json,re
from comprobar import *
def corta(x,n=0):
    if isinstance(x,dict):return {k:corta(v,n+1) for k,v in list(x.items())[:40]} if n<6 else "…"
    if isinstance(x,list):return [corta(v,n+1) for v in x[:2]]+([len(x)] if len(x)>2 else [])
    return x[:160] if isinstance(x,str) else x
b=json.load(open('busquedas.json'))
for h,u in(("www.autoscout24.de",b['europa'][0]['url']),("www.pistonheads.com","https://www.pistonheads.com/buy/honda/s2000")):
    rp=robots(h);print(h,'robots',rp and rp.can_fetch(AGENTE,u),u)
    if not rp or not rp.can_fetch(AGENTE,u):continue
    try:c,f,t=leer(u,4_000_000)
    except urllib.error.HTTPError as e:print('HTTP',e.code);continue
    print(c,f,len(t),titulo(t));m=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',t,re.S);print('next',bool(m),'ld',len(re.findall('application/ld\\+json',t)))
    if m:
        j=json.loads(m[1]);p=j['props']['pageProps'];print(list(p))
        def busca(x,r='',n=0):
            if n>7:return
            if isinstance(x,dict):
                for k,v in x.items():
                    if isinstance(v,list) and len(v)>5 and isinstance(v[0],dict):print('LISTA',r+'/'+k,len(v),json.dumps(corta(v[0]),ensure_ascii=False)[:3500])
                    else:busca(v,r+'/'+k,n+1)
        busca(p);print({k:p[k] for k in p if 'umber' in k or 'otal' in k and not isinstance(p[k],(dict,list))})
    else:
        i=t.find('/buy/listing/');print(t[max(0,i-1500):i+1800]);print(re.findall(r'self\.__next_f',t)[:1],[x[:600] for x in re.findall(r'.{300}\\"price\\".{300}',t)[:2]])
