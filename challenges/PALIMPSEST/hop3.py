import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
t=collections.defaultdict(collections.Counter)
for h in H:
    if h['kind']=='D' and len(ch[h['X']['c']])==2 and h['opts']:
        t[(len(h['opts']),)][('stop' if h['nxt']==-1 else ('first' if h['nxt']==ch[h['X']['c']][0] else 'second'))]+=1
for k,v in sorted(t.items()): print(k,dict(v))
# by pt/seed parity etc for 2-opts case
rows=[h for h in H if h['kind']=='D' and len(ch[h['X']['c']])==2 and len(h['opts'])==2]
lab=lambda h:'stop' if h['nxt']==-1 else ('first' if h['nxt']==ch[h['X']['c']][0] else 'second')
for nm,f in [('d',lambda h:h['d']),('new%3',lambda h:h['X']['new']%3),('new%2',lambda h:h['X']['new']%2),('old%2',lambda h:h['X']['old']%2),('pos',lambda h:h['X']['pos']),('(pt+new)%3',lambda h:(h['X']['pt']+h['X']['new'])%3),('(pt+old)%3',lambda h:(h['X']['pt']+h['X']['old'])%3),('(pt+new)%2',lambda h:(h['X']['pt']+h['X']['new'])%2),('(pt+old)%2',lambda h:(h['X']['pt']+h['X']['old'])%2)]:
    t=collections.defaultdict(collections.Counter)
    for h in rows: t[f(h)][lab(h)]+=1
    print(nm,{k:dict(v) for k,v in sorted(t.items())})
