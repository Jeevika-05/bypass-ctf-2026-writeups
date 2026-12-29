import itertools, zlib
from collections import defaultdict
from s_recurrence import solve_mod
def solve(files):
    card=files['rack-card.json']; p=card['field']; deg=card['degree']; ncol=card['value_columns']
    g=defaultdict(list)
    for name,b in files.items():
        if not name.startswith('shards/'): continue
        sid=name.split('/')[-1][:-4]
        g[b[:10]].append((sid,b[10],[int.from_bytes(b[11+2*i:13+2*i],'big') for i in range(ncol)]))
    chunks=[]; bad=[]
    for tag,sh in g.items():
        best=None
        for sub in itertools.combinations(sh,deg+1):
            V=[[pow(s[1],k,p) for k in range(deg+1)] for s in sub]
            coefs=[]
            for c in range(ncol):
                x=solve_mod(V,[s[2][c] for s in sub],p)
                if x is None: break
                coefs.append(x)
            if len(coefs)<ncol: continue
            agree=[s for s in sh if all(sum(coefs[c][k]*pow(s[1],k,p) for k in range(deg+1))%p==s[2][c] for c in range(ncol))]
            if best is None or len(agree)>len(best[0]): best=(agree,coefs)
        agree,coefs=best; bd=[s[0] for s in sh if s not in agree]; bad+=bd
        data=bytes(coefs[c][k] for k in range(deg+1) for c in range(ncol))
        done=False
        for w in (1,2,4):
            idx=int.from_bytes(data[:w],'big'); ln=data[w]; txt=data[w+1:w+1+ln]; crc=int.from_bytes(data[w+1+ln:w+5+ln],'big')
            if zlib.crc32(data[:w+1+ln])==crc and txt.isascii(): chunks.append((idx,txt.decode())); done=True; print(tag,'w',w,idx,txt,'bad',bd); break
        assert done,data
    chunks.sort()
    return ''.join(t for _,t in chunks)+'|'+','.join(sorted(bad))
