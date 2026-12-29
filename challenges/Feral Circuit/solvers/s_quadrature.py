import numpy as np, hashlib
def sets(x,bins):
    x=np.array(x,float).reshape(-1,64)
    F=np.abs(np.fft.fft(x,axis=1))[:,bins]
    out=[]
    for row in F:
        m=row.max(); out.append(frozenset(int(i) for i in np.where(row>0.4*m*(0.5))[0]) if False else frozenset(int(i) for i in np.where(row>0.3*m)[0]))
    return out
def solve(d):
    A=d['alphabet']; P=sets(d['pilot'],d['bins']); T=sets(d['target'],d['bins'])
    assert len(P)==32 and len(set(P))==32,(len(set(P)))
    from collections import Counter; print(Counter(len(s) for s in P))
    mp={s:A[i] for i,s in enumerate(P)}
    msg=''.join(mp[s] for s in T)
    print(msg, hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256'])
    return msg
