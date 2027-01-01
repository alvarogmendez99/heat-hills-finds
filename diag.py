import json,re
from comprobar import *
t=leer("https://www.autoscout24.de/robots.txt")[2];print(len(t))
g=[];on=False;prev=False
for l in t.splitlines():
    l=l.strip()
    if l.lower().startswith('user-agent'):
        on=(l.split(':',1)[1].strip()=='*') or (on and prev);prev=True
    elif l:prev=False
    if on and l:g.append(l)
print('GRUPO *:',len(g));print('\n'.join(g[:170]))
print('AGENTES:',re.findall(r'(?im)^user-agent:\s*(.+)$',t))
p=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',leer("https://www.pistonheads.com/buy/honda/s2000",4_000_000)[2],re.S)[1])['props']['pageProps']['__APOLLO_STATE__']
a=[k for k in p if k.startswith('Advert:')];print(len(a));print(json.dumps(p[a[0]],ensure_ascii=False)[:5000])
