import json,zlib
d=json.load(open('stage2_samples.json'));m0=d['m0'];m1=bytes(d['m1'])
ctl=json.loads(open('Saint_Marys_Circuit_full.vcd').read().split('\n')[10][len('$comment CONTROL '):-len(' $end')])
perm={};tot=0
for j in range(8):
    best=None
    for i in range(8):
        for c in (0,1):
            mm=sum((((r>>i)&1)^c)!=((b>>j)&1) for r,b in m0)
            if best is None or mm<best[0]: best=(mm,i,c)
    print(j,best);perm[j]=best;tot+=best[0]
print('faulty',tot)
assert sorted(p[1] for p in perm.values())==list(range(8))
# physical bus byte -> logical: logical bit i = bus_j ^ c where perm[j]=(.,i,c)
def unwire(b):
    r=0
    for j,(mm,i,c) in perm.items(): r|=(((b>>j)&1)^c)<<i
    return r
disp=bytes(unwire(b) for b in m1)
print(len(disp),zlib.crc32(disp)==ctl['anchor_crc32'],disp)
open('dispatch.txt','wb').write(disp)
