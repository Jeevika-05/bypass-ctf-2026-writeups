import json,hashlib
e=json.load(open('page16.json'))['evidence'][0]['json'];w=e['weights'];n=len(w);K=15
h=n//2
def half(idx):
    out=[(0,0,0,0)]  # count,sum,cube,mask
    for i in idx:
        out+=[(c+1,s+w[i],q+(i+1)**3,m|1<<i) for c,s,q,m in out]
    return out
L=half(range(h));R=half(range(h,n))
d={}
for c,s,q,m in R: d.setdefault((c,s,q),[]).append(m)
sols=[]
for c,s,q,m in L:
    for m2 in d.get((K-c,e['sum']-s,e['check']-q),[]): sols.append(m|m2)
print(len(sols))
for m in sols:
    ans=','.join(str(i) for i in range(n) if m>>i&1)
    print(ans,hashlib.sha256(ans.encode()).hexdigest()==e['answer_sha256'])
open('ans/16.txt','w').write(ans)
