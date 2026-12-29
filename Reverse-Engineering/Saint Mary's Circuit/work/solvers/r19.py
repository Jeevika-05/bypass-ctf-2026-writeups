import json,random,hashlib,zlib
from collections import Counter
load=lambda f:json.load(open(f))[0]['json']
# ---- part 1: network projection
d=load('rec19_1.json');nodes=d['nodes'];N=len(nodes);P=1000003
cal=d['label_calibration'];perm=[]
for j in range(N):     # slot j carries canonical vertex perm[j]
    score=[sum(a[i]==b[j] for a,b in cal) for i in range(N)]
    perm.append(score.index(max(score)));assert max(score)>=len(cal)-2
assert len(set(perm))==N
T=d['probe_tests'];rng=random.Random(19);adj=[None]*N
def solve(rows,n):
    basis={}
    for row in rows:
        row=[v%P for v in row]
        for c,b in basis.items():
            f=row[c]
            if f: row=[(x-f*y)%P for x,y in zip(row,b)]
        c=next((i for i in range(n) if row[i]),None)
        if c is None: continue
        iv=pow(row[c],-1,P);row=[x*iv%P for x in row]
        for q,b in basis.items():
            f=b[c]
            if f: basis[q]=[(x-f*y)%P for x,y in zip(b,row)]
        basis[c]=row
        if len(basis)==n: return [basis[i][n] for i in range(n)]
for j in range(N):
    v=perm[j];others=[i for i in range(N) if i!=v]
    data=[[t['probe'][i] for i in others]+[t['measured'][j]] for t in T]
    for it in range(3000):
        s=solve(rng.sample(data,len(data)),N-1)
        if s is None or any(x>1 for x in s): continue
        ok=sum(sum(a*b for a,b in zip(s,r))==r[-1] for r in data)
        if ok>=len(T)-d['max_corrupt_per_channel']:
            adj[v]={others[i] for i,x in enumerate(s) if x};break
    assert adj[v] is not None,('channel',j)
assert all((u in adj[v])==(v in adj[u]) for u in range(N) for v in range(N)),'not symmetric'
edges=sorted('%s>%s'%(nodes[u],nodes[v]) for u in range(N) for v in adj[u] if u<v)
a1=','.join(edges)+'|'+','.join(map(str,perm));print('edges',len(edges),a1[:120])
# ---- part 2: state echo (Mealy machine)
e=load('rec19_2.json');states=e['states'];I=e['input_symbols'];tr=e['traces']
first={}
for t in tr: first.setdefault((t['start'],t['inputs'][0]),set()).add(t['outputs'][0])
assert len(first)==len(states)*len(I) and all(len(v)==1 for v in first.values())
lam={k:v.pop() for k,v in first.items()};nxt={}
for s in states:
    for i in I:
        vote=Counter()
        for t in tr:
            if t['start']==s and t['inputs'][0]==i and len(t['inputs'])>1:
                for n in states:
                    if lam[n,t['inputs'][1]]==t['outputs'][1]: vote[n]+=1
        nxt[s,i]=vote.most_common(1)[0][0];print(s,i,vote.most_common(3),end='; ')
print()
ok=0
for t in tr:
    s=t['start']
    for c in t['inputs']: s=nxt[s,c]
    ok+=s==t['end']
print('traces reaching recorded end',ok,'/',len(tr))
rec=load('rec19_3.json') if False else [o['json'] for o in json.load(open('rec19_2.json')) if o['name']=='recording.json'][0]
s=rec['initial'];out=''
for o in rec['encoded']:
    c=next(i for i in I if lam[s,i]==o);out+=c;s=nxt[s,c]
print('terminal ok',s==rec['terminal'],'crc ok',zlib.crc32(out.encode())==rec['crc32'])
table='\n'.join('%s,%s,%d,%s'%(s,i,lam[s,i],nxt[s,i]) for s in states for i in I)
a2=out+'|'+hashlib.sha256(table.encode()).hexdigest();print(a2)
open('ans/19.txt','w').write(a1+'\n'+a2)
