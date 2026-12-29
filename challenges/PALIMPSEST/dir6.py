import pickle, collections
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
steps=[]
for r in data:
    w=list(r['w']); w0=list(r['w'])
    for pos,(c,d,k) in enumerate(r['lg']):
        steps.append(dict(c=c,d=d,w0=w0,w=list(w),pt=r['pt'],q=r['q'],seed=r['seed'],pos=pos,i=r['i']))
        w[c]=(w[c]+d)%26
print(len(steps))
def purity(c,f):
    t=collections.defaultdict(collections.Counter)
    for s in steps:
        if s['c']==c: t[f(s)][s['d']]+=1
    return sum(max(v.values()) for v in t.values()), sum(sum(v.values()) for v in t.values()), len(t)
res=[]
for c in range(10):
    base=purity(c,lambda s:0)
    for j in range(10):
        for nm,wk in (('w0',lambda s,j=j:s['w0'][j]),('w',lambda s,j=j:s['w'][j])):
            for mname,g in (('id',lambda x:x),('E',lambda x,j=j:x in E[j]),('%2',lambda x:x%2),('%3',lambda x:x%3),('%4',lambda x:x%4),('>12',lambda x:x>12)):
                p=purity(c,lambda s,wk=wk,g=g:g(wk(s)))
                res.append((p[0]/p[1],p[2],c,j,nm,mname,base[0]/base[1]))
res=[r for r in res if r[1]<=8]
res.sort(reverse=True)
for r in res[:25]: print(r)
print('----')
res2=[(r[0]-r[6],)+r for r in res if r[6]<0.9 and r[1]<=4]
res2.sort(reverse=True)
for r in res2[:25]: print(r)
