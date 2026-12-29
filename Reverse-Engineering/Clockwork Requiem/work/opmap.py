exec(open('work/vm.py').read())
exec(open('work/probe.py').read().split("ex = traces()")[1].split("print('out of range'")[0]) if False else None
import collections, itertools
ex = traces()
# output transform export[i] = state[perm[i]] ^ key[i], fitted from the traces
def decoded(ph): return [dec(p) for p in ph]
rough=[(run(b,decoded(ph)),a) for b,ph,a in ex]
perm={}
for i in range(80):
    n,j,k=max((collections.Counter(a[i]^s[j] for s,a in rough).most_common(1)[0][::-1]+(j,) for j in range(80)), key=lambda x:x[0]) and max(((c[0][1],j,c[0][0]) for j in range(80) for c in [collections.Counter(a[i]^s[j] for s,a in rough).most_common(1)]))
    perm[i]=(j,k)
def export(s): return bytes(s[perm[i][0]]^perm[i][1] for i in range(80))
res=[]
for m in itertools.permutations(range(7)):
    ok=sum(export(run(b,[(m[o],a,bb) for o,a,bb in decoded(ph)]))==a for b,ph,a in ex)
    res.append((ok,m))
res.sort(reverse=True)
print(res[:4])
