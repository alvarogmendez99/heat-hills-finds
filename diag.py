import json,re
from comprobar import *
def corta(x,n=0):
    if isinstance(x,dict):return {k:corta(v,n+1) for k,v in list(x.items())[:45]}
    if isinstance(x,list):return [corta(v,n+1) for v in x[:2 if n<2 else 9]]
    return x[:170] if isinstance(x,str) else x
u="https://www.autoscout24.de/lst/nissan/350z?atype=C&cy=A%2CB%2CD%2CF%2CI%2CL%2CNL&damaged_listing=exclude&sort=price&desc=0&ustate=N%2CU&fregfrom=2003&fregto=2009&kmto=200000"
c,f,t=leer(u,5_000_000);print(c,f[:60],len(t),titulo(t));m=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',t,re.S);print(bool(m))
if m:
    p=json.loads(m[1])['props']['pageProps'];print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in p.items()});L=p.get('listings') or [];print(json.dumps(corta(L[0]),ensure_ascii=False)[:5500] if L else '')
