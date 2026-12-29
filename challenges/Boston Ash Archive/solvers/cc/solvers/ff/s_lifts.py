import hashlib
def solve(d):
    c=[int(x) for x in d['terminal']]
    for i,j,k in reversed(d['operations']):
        assert i!=j; c[i]-=k*c[j]*c[j]
    ans=','.join(map(str,c)); print(hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']); return ans
