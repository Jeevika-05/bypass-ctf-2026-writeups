import itertools, zlib
def canon(lengths):
    syms=sorted(lengths,key=lambda s:(lengths[s],s)); code={}; c=0; prev=lengths[syms[0]]
    for i,s in enumerate(syms):
        L=lengths[s]
        if i>0: c=(c+1)<<(L-prev) if True else c
        code[s]=(c,L); prev=L
    return code
def canon2(lengths):
    syms=sorted(lengths,key=lambda s:(lengths[s],s)); code={}; c=0; prev=None
    for s in syms:
        L=lengths[s]
        if prev is not None: c=(c+1)<<(L-prev)
        code[s]=(c,L); prev=L
    return code
def solve(d):
    pl=d['partial_lengths']; unk=sorted(k for k,v in pl.items() if v is None); ms=d['erased_length_multiset']; T=d['transmitted_bits']; N=len(T); n=d['plaintext_length']
    # lane layout
    lanes=[list(range(i,N,4)) for i in range(4)]; order=[p for l in lanes for p in l]   # transmitted index t -> raw position order[t]
    (w1s,w1e),(w2s,w2e)=d['burst_windows']
    bl=d['burst_lengths']
    res=[]
    for perm in set(itertools.permutations(ms)):
        L=dict(pl); L.update(dict(zip(unk,perm)))
        if sum(2.0**-v for v in L.values())!=1.0: continue
        code=canon2(L); dec={(v[0],v[1]):k for k,v in code.items()}
        for l1 in bl:
            for s1 in range(w1s,w1e-l1+1):
                for l2 in bl:
                    for s2 in range(w2s,w2e-l2+1):
                        t=list(T)
                        for s,l in ((s1,l1),(s2,l2)):
                            for q in range(s,s+l): t[q]='1' if t[q]=='0' else '0'
                        raw=['0']*N
                        for ti,pos in enumerate(order): raw[pos]=t[ti]
                        bits=''.join(raw); i=0; out=[]; ok=True
                        while len(out)<n:
                            c=0;ln=0
                            while True:
                                if i>=N: ok=False;break
                                c=(c<<1)|int(bits[i]); i+=1; ln+=1
                                if (c,ln) in dec: out.append(dec[(c,ln)]); break
                                if ln>9: ok=False;break
                            if not ok: break
                        if ok and i==N:
                            msg=''.join(out)
                            if zlib.crc32(msg.encode())==d['crc32']: res.append((msg,s1,l1,s2,l2,L))
    print('solutions',len(res)); assert len(res)==1
    msg,s1,l1,s2,l2,L=res[0]
    return '%s|%d:%d,%d:%d|%s'%(msg,s1,l1,s2,l2,','.join('%s:%d'%(k,L[k]) for k in unk))
