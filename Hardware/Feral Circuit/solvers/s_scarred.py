import zlib, itertools
from collections import Counter
def ed(a,b):
    prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]
        for j,cb in enumerate(b,1): cur.append(min(prev[j]+1,cur[-1]+1,prev[j-1]+(ca!=cb)))
        prev=cur
    return prev[-1]
def align_votes(ref,s):
    # returns for each ref position the aligned char in s (or None for gap)
    n,m=len(ref),len(s); D=[[0]*(m+1) for _ in range(n+1)]
    for i in range(n+1): D[i][0]=i
    for j in range(m+1): D[0][j]=j
    for i in range(1,n+1):
        for j in range(1,m+1): D[i][j]=min(D[i-1][j]+1,D[i][j-1]+1,D[i-1][j-1]+(ref[i-1]!=s[j-1]))
    i,j=n,m; res=[None]*n
    while i>0 and j>0:
        if D[i][j]==D[i-1][j-1]+(ref[i-1]!=s[j-1]): res[i-1]=s[j-1]; i-=1; j-=1
        elif D[i][j]==D[i-1][j]+1: i-=1
        else: j-=1
    return res
def recover(copies,L,crc,alpha):
    # reference: copy with min total edit distance, adjust to length L by padding handled via votes
    ref=min(copies,key=lambda c:sum(ed(c,o) for o in copies))
    for _ in range(4):
        votes=[Counter() for _ in ref]
        for c in copies:
            for k,ch in enumerate(align_votes(ref,c)):
                if ch is not None: votes[k][ch]+=1
        cons=''.join(v.most_common(1)[0][0] if v else '?' for v in votes)
        if zlib.crc32(cons.encode())==crc and all(ed(cons,c)<=2 for c in copies): return cons
        ref=cons
    # local search around consensus (single/double edits)
    base=ref
    cands={base}
    def nbrs(s):
        for i in range(len(s)+1):
            for ch in alpha: yield s[:i]+ch+s[i:]
        for i in range(len(s)): yield s[:i]+s[i+1:]
        for i in range(len(s)):
            for ch in alpha: yield s[:i]+ch+s[i+1:]
    for s in list(nbrs(base)):
        if len(s)==L and zlib.crc32(s.encode())==crc: return s
    for s1 in list(nbrs(base)):
        if abs(len(s1)-L)>1: continue
        for s in nbrs(s1):
            if len(s)==L and zlib.crc32(s.encode())==crc and all(ed(s,c)<=2 for c in copies): return s
    return None
def solve(d):
    out={}
    for r in d['records']:
        o=recover(r['copies'],d['original_length'],r['crc32'],d['alphabet']); print(r['index'],o); assert o and len(o)==d['original_length']; out[r['index']]=o
    return ''.join(out[k] for k in sorted(out))
