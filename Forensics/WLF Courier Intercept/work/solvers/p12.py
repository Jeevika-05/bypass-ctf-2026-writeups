import json,hashlib
e=json.load(open('page12.json'))['evidence'][0]['json']
pr=e['probes'];n=len(pr)
p={a:b for _,a,b in pr}
assert len(p)==n and sorted(p)==list(range(n))
# single cycle check
x=0;c=0
while True:
    x=p[x];c+=1
    if x==0:break
print('cycle',c)
inv={v:k for k,v in p.items()}
ans=','.join(str(inv[t]) for t in e['target']);print(ans)
print(hashlib.sha256(ans.encode()).hexdigest()==e['answer_sha256'])
open('ans/12.txt','w').write(ans)
