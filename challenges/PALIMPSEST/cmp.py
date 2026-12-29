import pickle, collections, itertools
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
rows=[]
for r in data:
    w0=list(r['w']); w=list(r['w'])
    for pos,(c,d,k) in enumerate(r['lg']):
        rows.append((c,d,list(w0),list(w),r))
        w[c]=(w[c]+d)%26
print(len(rows))
res=[]
for c in range(10):
    sub=[x for x in rows if x[0]==c]
    for j in range(10):
        if j==c: continue
        for src,idx in (('w0',2),('w',3)):
            for nm,f in (('lt',lambda a,b:a<b),('circ',lambda a,b:(b-a)%26<13),('circ13',lambda a,b:(b-a)%26<=13)):
                ok=sum(1 for x in sub if (x[1]==1)==f(x[idx][c],x[idx][j]))
                n=len(sub); res.append((max(ok,n-ok)/n,n,c,j,src,nm,ok>n-ok))
res.sort(reverse=True)
for r in res[:15]: print(r)
