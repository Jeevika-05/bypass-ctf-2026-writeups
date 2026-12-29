import hashlib
def solve(d):
    p={}
    for x,a,b in d['probes']: assert p.setdefault(a,b)==b
    print('known',len(p)); inv={v:k for k,v in p.items()}
    ans=','.join(str(inv[t]) for t in d['target']); print(hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']); return ans
