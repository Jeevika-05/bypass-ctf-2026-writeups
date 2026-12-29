import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(4); cal=e['calibration.json']; pr=e['program.json']
tr=cal['compound_traces']; NR=cal['registers']
NAMES=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
ops=sorted({i[0] for t in tr for i in t['instructions']}|{i[0] for i in pr['instructions']})
assert len(ops)==7
def step(r,n,a,b):
    if n=='XOR': r[a]^=b
    elif n=='ADD': r[a]=(r[a]+b)&255
    elif n=='ROL': s=b%8; r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
    elif n=='MUL': r[a]=r[a]*(b|1)&255
    else:
        if a==b or b>=NR: raise ValueError
        if n=='SWAP': r[a],r[b]=r[b],r[a]
        elif n=='MIX': r[a]=(r[a]+r[b])&255
        else: r[a]^=r[b]
pre=[(bytes.fromhex(t['before']),bytes.fromhex(t['exported_after']),t['instructions']) for t in tr]
sols=[]
for p in itertools.permutations(NAMES):
    M=dict(zip(ops,p)); cand=[set(range(NR)) for _ in range(NR)]
    try:
        for bef,aft,ins in pre:
            r=list(bef)
            for o,a,b in ins: step(r,M[o],a,b)
            for j in range(NR):
                cand[j]&={i for i in cand[j] if r[i]==aft[j]}
                if not cand[j]: raise ValueError
    except ValueError: continue
    sols.append((M,cand))
print(len(sols),[[len(c) for c in s[1]] for s in sols])
assert len(sols)==1
M,cand=sols[0]
assert all(len(c)==1 for c in cand); perm=[min(c) for c in cand]
term=bytes.fromhex(pr['exported_terminal']); r=[0]*NR
for j,i in enumerate(perm): r[i]=term[j]
for o,a,b in reversed(pr['instructions']):
    n=M[o]
    if n=='ADD': r[a]=(r[a]-b)&255
    elif n=='ROL': step(r,n,a,(8-b%8)%8)
    elif n=='MUL': r[a]=r[a]*pow(b|1,-1,256)&255
    elif n=='MIX': r[a]=(r[a]-r[b])&255
    else: step(r,n,a,b)
save(4,'%s|%s|%s'%(bytes(r).hex(),','.join(map(str,perm)),','.join('%d:%s'%(o,M[o]) for o in ops)))
