import itertools, hashlib
M=0xffff
NAMES=['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR']
def fwd(r,op,a,b):
    if op=='XOR': r[a]^=b
    elif op=='ADD': r[a]=(r[a]+b)&M
    elif op=='ROT': s=b%16; r[a]=((r[a]<<s)|(r[a]>>(16-s)))&M
    elif op=='SWAP': r[a],r[b]=r[b],r[a]
    elif op=='MIX': r[a]=(r[a]+r[b])&M
    elif op=='MUL': r[a]=(r[a]*(2*b+1))&M
    elif op=='ANDXOR': r[a]^=(r[b]&0xfff0)
def inv(r,op,a,b):
    if op=='XOR': r[a]^=b
    elif op=='ADD': r[a]=(r[a]-b)&M
    elif op=='ROT': s=b%16; r[a]=((r[a]>>s)|(r[a]<<(16-s)))&M
    elif op=='SWAP': r[a],r[b]=r[b],r[a]
    elif op=='MIX': assert a!=b; r[a]=(r[a]-r[b])&M
    elif op=='MUL': r[a]=(r[a]*pow(2*b+1,-1,65536))&M
    elif op=='ANDXOR': assert a!=b; r[a]^=(r[b]&0xfff0)
def solve(d):
    probes=d['probes']; ops=sorted({i[0] for p in probes for i in p[1]}|{i[0] for i in d['program']})
    assert len(ops)==7,ops
    good=[]
    for order in itertools.permutations(NAMES):
        mp=dict(zip(ops,order)); ok=True
        for init,ins,fin in probes:
            r=list(init)
            for o,a,b in ins: fwd(r,mp[o],a,b)
            if r!=fin: ok=False;break
        if ok: good.append(mp)
    print('mappings',len(good),good[:1])
    mp=good[0]
    r=list(d['terminal'])
    for o,a,b in reversed(d['program']): inv(r,mp[o],a,b)
    f=list(r)
    for o,a,b in d['program']: fwd(f,mp[o],a,b)
    assert f==d['terminal']
    ans=','.join(map(str,r))
    print('sha ok:',hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
    return ans
