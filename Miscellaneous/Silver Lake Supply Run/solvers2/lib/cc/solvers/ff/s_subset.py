import hashlib
from collections import defaultdict
def solve(d):
    w=d['weights']; n=len(w); h=n//2; S=d['sum']; C=d['check']; K=15
    cube=[(i+1)**3 for i in range(n)]
    L=defaultdict(list)
    for m in range(1<<h):
        s=c=k=0
        for i in range(h):
            if m>>i&1: s+=w[i]; c+=cube[i]; k+=1
        if k<=K: L[(k,s,c)].append(m)
    sols=[]
    for m in range(1<<(n-h)):
        s=c=k=0
        for i in range(n-h):
            if m>>i&1: s+=w[h+i]; c+=cube[h+i]; k+=1
        for lm in L.get((K-k,S-s,C-c),[]):
            sols.append(sorted([i for i in range(h) if lm>>i&1]+[h+i for i in range(n-h) if m>>i&1]))
    print('sols',len(sols)); assert len(sols)==1
    ans=','.join(map(str,sols[0])); print(hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']); return ans
