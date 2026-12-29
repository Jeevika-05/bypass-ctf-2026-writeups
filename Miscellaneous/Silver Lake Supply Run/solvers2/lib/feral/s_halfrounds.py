import hashlib
def solve(d):
    for hi_is_L in (True,False):
        F={};G={};ok=True
        sp=(lambda b:(b>>4,b&15)) if hi_is_L else (lambda b:(b&15,b>>4))
        for i,o in d['probes']:
            L0,R0=sp(i); L1,R1=sp(o)
            f=L1^L0; g=R1^R0
            if F.setdefault(R0,f)!=f or G.setdefault(L1,g)!=g: ok=False;break
        if not ok: continue
        print('hi_is_L',hi_is_L,'F',len(F),'G',len(G))
        out=bytearray()
        for b in d['target']:
            L1,R1=sp(b); R0=R1^G[L1]; L0=L1^F[R0]
            out.append((L0<<4|R0) if hi_is_L else (R0<<4|L0))
        print(bytes(out),hashlib.sha256(bytes(out)).hexdigest()==d['answer_sha256'])
        if hashlib.sha256(bytes(out)).hexdigest()==d['answer_sha256']: return bytes(out).decode()
    raise Exception('none')
