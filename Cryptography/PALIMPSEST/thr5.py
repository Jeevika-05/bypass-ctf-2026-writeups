import pickle, collections
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
# build steps with variants of parent window
steps=collections.defaultdict(list)  # (msg,c)->list
for r in data:
    w0=list(r['w']); w=list(r['w']); fin=list(w0)
    for (c,d,k) in r['lg']: fin[c]=(fin[c]+d)%26
    for pos,(c,d,k) in enumerate(r['lg']):
        new=(w[c]+d)%26
        p=par[c]
        steps[(r['msg'],c)].append(dict(i=r['i'],pos=pos,d=d,new=new,pw0=w0[p] if p>=0 else -1,pwcur=w[p] if p>=0 else -1,pwfin=fin[p] if p>=0 else -1,
                                       nxt=r['lg'][pos+1][0] if pos+1<len(r['lg']) else -1, sibs=[w0[s] for s in ch[p] if s!=c] if p>=0 else []))
        w[c]=new
res=collections.defaultdict(collections.Counter)
for (msg,c),l in steps.items():
    for a,b in zip(l,l[1:]):
        if a['pos']==0 or c==0: continue
        for v in ('pw0','pwcur','pwfin'):
            res[(c,v)][(a['new']<a[v])==(a['d']!=b['d'])]+=1
for c in range(1,5):
    print(c,{v:dict(res[(c,v)]) for v in ('pw0','pwcur','pwfin')})
print('-----')
for c in (1,2,3,4,0):
    t=collections.defaultdict(collections.Counter)
    for (msg,cc),l in steps.items():
        if cc!=c: continue
        for a,b in zip(l,l[1:]):
            if a['pos']==0: continue
            rel=('<' if a['new']<a['pwcur'] else '>=') if c>0 else 'root'
            t[(rel,a['d'],a['nxt'])][b['d']]+=1
    print('wheel',c)
    for k,v in sorted(t.items(),key=str): print('  ',k,'->dnext',dict(v))
