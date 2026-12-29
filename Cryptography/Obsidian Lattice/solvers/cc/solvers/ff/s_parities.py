import zlib
def solve(d):
    w=d['width']; N=w*w; known={int(k):v for k,v in d['known'].items()}
    unk=[i for i in range(N) if i not in known]; col={c:k for k,c in enumerate(unk)}
    rows=[]
    for pr in d['parities']:
        m=0; rhs=pr['parity']
        for c in pr['cells']:
            if c in known: rhs^=known[c]
            else: m|=1<<col[c]
        rows.append((m,rhs))
    # gaussian elimination over GF(2)
    piv={}
    for m,r in rows:
        for pc,(pm,pr_) in piv.items():
            if (m>>pc)&1: m^=pm; r^=pr_
        if m==0:
            assert r==0,'inconsistent'; continue
        pc=m.bit_length()-1
        for k,(pm,pr_) in list(piv.items()):
            if (pm>>pc)&1: piv[k]=(pm^m,pr_^r)
        piv[pc]=(m,r)
    print('unknowns',len(unk),'rank',len(piv)); assert len(piv)==len(unk)
    val={}
    for pc,(m,r) in piv.items(): assert m==1<<pc; val[unk[pc]]=r
    img=''.join(str(known[i] if i in known else val[i]) for i in range(N))
    print('crc ok',zlib.crc32(img.encode())==d['checksum']); return img
