import json
from buscar import *
n=json.load(open('guardados.json'));print('EU',len(n),'con telefono',sum(1 for c in n if c.get('wa') or c.get('tl')),'sin cv',sum(1 for c in n if c.get('q')==anadir.HOY and c['t'].startswith('0 CV')))
k=json.load(open('guardados_uk.json'));print('UK',len(k),'PH con foto',sum(1 for c in k if 'pistonheads' in c['u'] and c['i']),[ (c['n'],c['a'],c['p'],c['mi'],c['l'],c['s']) for c in k if c.get('q')==anadir.HOY][-25:])
e=datos("https://www.pistonheads.com/buy/honda/s2000",Normas("www.pistonheads.com"))["__APOLLO_STATE__"];print(json.dumps(next(v for a,v in e.items() if a.startswith('Seller:')),ensure_ascii=False)[:1500])
