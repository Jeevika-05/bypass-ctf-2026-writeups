import hashlib
def solve(d):
    p=d['p']; g=d['calibration'][0][0]; tab={}; x=1
    for e in range(65536): tab[x]=e; x=x*g%p
    ex=[tab[v] for b,v in d['calibration']]; print(ex)
    assert all(e%2==1 for e in ex)
    out=bytes(pow(t,pow(ex[j%8],-1,65536),p) for j,t in enumerate(d['target']))
    print(out,hashlib.sha256(out).hexdigest()==d['answer_sha256']); return out.decode()
