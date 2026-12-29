import json,itertools,hashlib
# ---- part 2: state bus
o=json.loads(open('rec02_2.json','rb').read())[0]['json']
T={(s,o_):(i,n) for s,i,o_,n in o['probes']}
st=0;ins=[]
for y in o['target']:
    i,n=T[(st,y)];ins.append(i);st=n
a2=''.join(map(str,ins));print(a2,hashlib.sha256(a2.encode()).hexdigest()==o['answer_sha256'])
# ---- part 1: clockwork oracle
d=json.loads(open('rec02_1.json','rb').read())
cal=[e['json'] for e in d if e['name']=='calibration.json'][0];prog=[e['json'] for e in d if e['name']=='program.json'][0]
NAMES=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def rol(x,k): k%=8;return ((x<<k)|(x>>(8-k)))&255 if k else x
def step(r,name,a,b):
    if name=='XOR': r[a]^=b
    elif name=='ADD': r[a]=(r[a]+b)&255
    elif name=='ROL': r[a]=rol(r[a],b)
    elif name=='SWAP': r[a],r[b]=r[b],r[a]
    elif name=='MIX': r[a]=(r[a]+r[b])&255
    elif name=='MUL': r[a]=(r[a]*(b|1))&255
    elif name=='XORMIX': r[a]^=r[b]
opcodes=sorted({i[0] for t in cal['compound_traces'] for i in t['instructions']})
traces=[(bytes.fromhex(t['before']),t['instructions'],bytes.fromhex(t['exported_after'])) for t in cal['compound_traces']]
sol=None;R=cal['registers']
for perm in itertools.permutations(NAMES):
    m=dict(zip(opcodes,perm));ok=True;cand=[set(range(R)) for _ in range(R)]
    try:
        for before,ins,exp in traces:
            r=list(before)
            for op,a,b in ins:
                if m[op] in('SWAP','MIX','XORMIX') and (a>=R or b>=R or a==b): raise IndexError
                if m[op] not in('SWAP','MIX','XORMIX') and a>=R: raise IndexError
                step(r,m[op],a,b)
            for slot in range(R):
                cand[slot]={c for c in cand[slot] if r[c]==exp[slot]}
                if not cand[slot]: raise IndexError
    except IndexError: continue
    sol=(m,cand);break
m,cand=sol;print(m,[sorted(c) for c in cand])
# resolve permutation (should be unique)
perm=[None]*R
for _ in range(R):
    for s in range(R):
        if len(cand[s])==1:
            v=next(iter(cand[s]))
            for t in range(R):
                if t!=s: cand[t].discard(v)
perm=[next(iter(c)) for c in cand];assert sorted(perm)==list(range(R));print(perm)
exp=bytes.fromhex(prog['exported_terminal']);r=[0]*R
for slot in range(R): r[perm[slot]]=exp[slot]
def inv(m,op,a,b,r):
    n=m[op]
    if n in('XOR','SWAP','XORMIX'): step(r,n,a,b)
    elif n=='ADD': r[a]=(r[a]-b)&255
    elif n=='ROL': r[a]=rol(r[a],(8-b%8)%8)
    elif n=='MIX': r[a]=(r[a]-r[b])&255
    elif n=='MUL': r[a]=(r[a]*pow(b|1,-1,256))&255
for op,a,b in reversed(prog['instructions']): inv(m,op,a,b,r)
a1='%s|%s|%s'%(bytes(r).hex(),','.join(map(str,perm)),','.join('%d:%s'%(k,m[k]) for k in sorted(m)))
print(a1)
open('ans/2.txt','w').write(a1+'\n'+a2)
