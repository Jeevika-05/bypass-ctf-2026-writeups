import pickle, collections, itertools
from ptrwalk import E, par, ch, enc, samples
data=pickle.load(open('learn2.pkl','rb'))
S={m['id']:m for m in samples}
steps=[]
for r in data:
    w=list(r['w']); w0=list(r['w']); ctl=ord(S[r['msg']]['ciphertext'][r['i']])-65
    for pos,(c,d,k) in enumerate(r['lg']):
        V={'pt':r['pt'],'ct':ctl,'seed':r['seed'],'q':r['q'],'c':c,'pos':pos,'i':r['i'],'oldc':w[c],'par_w':w[par[c]] if par[c]>=0 else 0,
           'sumw':sum(w0)}
        for j in range(10): V[f'w{j}']=w0[j]
        steps.append((V,d)); w[c]=(w[c]+d)%26
names=list(steps[0][0].keys())
base=max(sum(1 for V,d in steps if d==1),sum(1 for V,d in steps if d==-1))/len(steps)
print(len(steps),base)
res=[]
for n1,n2 in itertools.combinations(names,2):
    for m1 in (2,3,4,5,6,7,8,10,13):
        for m2 in (2,3,4,5,6,7,8,10,13):
            t=collections.defaultdict(collections.Counter)
            for V,d in steps: t[(V[n1]%m1,V[n2]%m2)][d]+=1
            if len(t)>40: continue
            p=sum(max(v.values()) for v in t.values())/len(steps)
            res.append((p,len(t),n1,m1,n2,m2))
res.sort(reverse=True)
for r in res[:15]: print(r)
