import sys,os,collections,base64; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(8); fx=e['assembler-fixtures.json']; ct=e['compound-traces.json']; pr=e['program.bin']
F=fx['fixtures']; NR=ct['registers']
order=[];mask=[]
for j in range(3):
    best=max((c,i,m) for i in range(3) for m,c in [collections.Counter(f['logical'][i]^bytes.fromhex(f['packed'])[j] for f in F).most_common(1)[0]])
    assert best[0]>=len(F)-fx['faults']; order.append(best[1]); mask.append(best[2])
print(order,mask)
def unpack(b):
    assert len(b)%3==0
    out=[]
    for k in range(0,len(b),3):
        x=[0]*3
        for j in range(3): x[order[j]]=b[k+j]^mask[j]
        out.append(x)
    return out
prog=unpack(base64.b64decode(pr['base64']))
tr=[(bytes.fromhex(t['before']),bytes.fromhex(t['exported_after']),unpack(bytes.fromhex(t['packed_stream']))) for t in ct['traces']]
NAMES=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
ops=sorted({i[0] for t in tr for i in t[2]}|{i[0] for i in prog}); assert len(ops)==7,ops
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
sols=[]
for p in itertools.permutations(NAMES):
    M=dict(zip(ops,p)); cand=[set(range(NR)) for _ in range(NR)]
    try:
        for bef,aft,ins in tr:
            r=list(bef)
            for o,a,b in ins: step(r,M[o],a,b)
            for j in range(NR):
                cand[j]={i for i in cand[j] if r[i]==aft[j]}
                if not cand[j]: raise ValueError
    except (ValueError,IndexError): continue
    sols.append((M,cand))
print(len(sols))
assert len(sols)==1
M,cand=sols[0]; assert all(len(c)==1 for c in cand); perm=[min(c) for c in cand]
term=bytes.fromhex(e['terminal.json']['exported']); r=[0]*NR
for j,i in enumerate(perm): r[i]=term[j]
for o,a,b in reversed(prog):
    n=M[o]
    if n=='ADD': r[a]=(r[a]-b)&255
    elif n=='ROL': step(r,n,a,(8-b%8)%8)
    elif n=='MUL': r[a]=r[a]*pow(b|1,-1,256)&255
    elif n=='MIX': r[a]=(r[a]-r[b])&255
    else: step(r,n,a,b)
J=lambda v:','.join(map(str,v))
save(8,'%s|%s|%s|%s|%s'%(bytes(r).hex(),J(order),J(mask),J(perm),J('%d:%s'%(o,M[o]) for o in ops)))
