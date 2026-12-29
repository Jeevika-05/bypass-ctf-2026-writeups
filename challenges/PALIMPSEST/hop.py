import pickle, collections, itertools, sys
from ptrwalk import E, par, ch, samples
data=pickle.load(open('learn2.pkl','rb'))
S={m['id']:m for m in samples}
H=[]  # hop records
for r in data:
    w=list(r['w']); L=len(r['lg']); ctl=ord(S[r['msg']]['ciphertext'][r['i']])-65
    vis=[]
    for pos,(c,d,k) in enumerate(r['lg']):
        old=w[c]; new=(old+d)%26
        nxt=r['lg'][pos+1][0] if pos+1<L else -1
        vis.append(c)
        if new in E[c]: opts=[par[c]] if par[c]>=0 and par[c] not in vis else []
        else: opts=[x for x in ch[c] if x not in vis]
        X=dict(pt=r['pt'],ct=ctl,seed=r['seed'],q=r['q'],c=c,pos=pos,old=old,new=new,wq=r['w'][r['q']],pw=w[par[c]] if par[c]>=0 else 0,
               c0=w[ch[c][0]] if ch[c] else 0,c1=w[ch[c][1]] if len(ch[c])>1 else 0, i=r['i'])
        for j in range(10): X[f'w{j}']=w[j]
        H.append(dict(X=X,d=d,nxt=nxt,opts=opts,kind='U' if new in E[c] else 'D',msg=r['msg']))
        w[c]=new
pickle.dump(H,open('hops.pkl','wb'))
targets={
 'dir':[h for h in H],
 'cont':[h for h in H if h['opts']],
 'child':[h for h in H if len(h['opts'])==2 and h['nxt']!=-1],
}
tval={'dir':lambda h:h['d'],'cont':lambda h:h['nxt']!=-1,'child':lambda h:h['nxt']==h['opts'][0]}
for tn,hs in targets.items():
    base=collections.Counter(tval[tn](h) for h in hs); print(tn,len(hs),dict(base))
    names=list(hs[0]['X'].keys())
    res=[]
    for n1 in names:
        for n2 in names+[None]:
            for a in (1,-1):
              for m in (2,3,4,5,6,7,8,9,10,11,13,26):
                if n2 is None and a==-1: continue
                t=collections.defaultdict(collections.Counter)
                for h in hs:
                    v=(h['X'][n1]+(a*h['X'][n2] if n2 else 0))%m
                    t[v][tval[tn](h)]+=1
                p=sum(max(v.values()) for v in t.values())/len(hs)
                res.append((p,n1,n2,a,m))
    res.sort(key=lambda r:-r[0])
    for r in res[:8]: print('  ',r)
