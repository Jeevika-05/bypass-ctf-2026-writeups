import itertools, base64
from collections import Counter
def sim_op(regs, op, a, b):
    r=regs; n=len(r); a%=n
    if op=='XOR': r[a]^=b
    elif op=='ADD': r[a]=(r[a]+b)&255
    elif op=='ROL': s=b%8; r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
    elif op=='SWAP': bb=b%n; r[a],r[bb]=r[bb],r[a]
    elif op=='MIX': r[a]=(r[a]+r[b%n])&255
    elif op=='MUL': r[a]=(r[a]*(b|1))&255
    elif op=='XORMIX': r[a]^=r[b%n]
def inv_op(r, op, a, b):
    n=len(r); a%=n
    if op=='XOR': r[a]^=b
    elif op=='ADD': r[a]=(r[a]-b)&255
    elif op=='ROL': s=b%8; r[a]=((r[a]>>s)|(r[a]<<(8-s)))&255
    elif op=='SWAP': bb=b%n; r[a],r[bb]=r[bb],r[a]
    elif op=='MIX': r[a]=(r[a]-r[b%n])&255
    elif op=='MUL': r[a]=(r[a]*pow(b|1,-1,256))&255
    elif op=='XORMIX': r[a]^=r[b%n]
NAMES=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def solve(files):
    fx=files['assembler-fixtures.json']['fixtures']; tr=files['compound-traces.json']
    prog=files['program.bin']; term=bytes.fromhex(files['terminal.json']['exported'])
    n=tr['registers']
    # packing
    perm=[];masks=[]
    for k in range(3):
        best=None
        for f in range(3):
            c=Counter(bytes.fromhex(x['packed'])[k]^x['logical'][f] for x in fx)
            m,cnt=c.most_common(1)[0]
            if best is None or cnt>best[0]: best=(cnt,f,m)
        perm.append(best[1]);masks.append(best[2]); 
    print('perm',perm,'masks',masks)
    def unpack(bs):
        L=[0,0,0]
        for k in range(3): L[perm[k]]=bs[k]^masks[k]
        return L
    opvals=sorted(set(unpack(bytes.fromhex(x['packed']))[0] for x in fx if True))
    # use logical values from fixtures (majority) for opcode set
    allp=[bytes.fromhex(t['packed_stream']) for t in tr['traces']]+[prog]
    cnt=Counter(unpack(p[i:i+3])[0] for p in allp for i in range(0,len(p),3))
    print(cnt); opvals=sorted(cnt); assert len(opvals)==7
    traces=[]
    for t in tr['traces']:
        ps=bytes.fromhex(t['packed_stream'])
        ins=[unpack(ps[i:i+3]) for i in range(0,len(ps),3)]
        traces.append((list(bytes.fromhex(t['before'])),ins,list(bytes.fromhex(t['exported_after']))))
    sols=[]
    for ordr in itertools.permutations(NAMES):
        mp=dict(zip(opvals,ordr))
        ok=True; cand=[set(range(n)) for _ in range(n)]
        for before,ins,exp in traces:
            r=before[:]
            try:
                for o,a,b in ins:
                    sim_op(r,mp[o],a,b)
            except KeyError: ok=False;break
            for j in range(n):
                cand[j]={i for i in cand[j] if r[i]==exp[j]}
                if not cand[j]: ok=False;break
            if not ok:break
        if ok: sols.append((mp,cand))
    print('mappings consistent',len(sols))
    mp,cand=sols[0]; print(cand)
    assert all(len(c)==1 for c in cand), 'ambiguous export'
    ex=[next(iter(c)) for c in cand]
    # reverse program
    r=[0]*n
    for j in range(n): r[ex[j]]=term[j]
    ins=[unpack(prog[i:i+3]) for i in range(0,len(prog),3)]
    for o,a,b in reversed(ins): inv_op(r,mp[o],a,b)
    # verify forward
    f=bytes(r); r2=list(f)
    for o,a,b in ins: sim_op(r2,mp[o],a,b)
    assert bytes(r2[ex[j]] for j in range(n))==term
    return '|'.join([bytes(r).hex(), ','.join(map(str,perm)), ','.join(map(str,masks)), ','.join(map(str,ex)), ','.join('%d:%s'%(k,mp[k]) for k in sorted(mp))])
