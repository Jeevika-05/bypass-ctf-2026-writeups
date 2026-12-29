import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(7); j=e['loom.json']; W=j['width']; MK=(1<<W)-1
rotl=lambda v,k:((v<<k)|(v>>(W-k)))&MK
def F(B,rule):
    L=rotl(B,1); R=rotl(B,W-1); o=0   # L: bit i holds cell i-1, R: cell i+1
    for n in range(8):
        if rule>>n&1:
            o|=(L if n&4 else ~L)&(B if n&2 else ~B)&(R if n&1 else ~R)
    return o&MK
sols=[]
for rule in range(256):
    res=[]
    c=j['calibration'][0]; A,B=c['initial']
    for _ in range(c['steps']): A,B=B,A^F(B,rule)
    for k in range(W):
        if [rotl(A,k),rotl(B,k)]!=c['exported']: continue
        ok=True
        for c2 in j['calibration'][1:]:
            a,b=c2['initial']
            for _ in range(c2['steps']): a,b=b,a^F(b,rule)
            if [rotl(a,k),rotl(b,k)]!=c2['exported']: ok=False;break
        if ok: sols.append((rule,k))
print(sols)
assert len(sols)==1
rule,k=sols[0]
A,B=[rotl(v,(W-k)%W) for v in j['exported_terminal']]
for _ in range(j['main_steps']): A,B=B^F(A,rule),A
# "rotated left": integer rotate-left by k (argv 'string' reports the bit-string direction)
save(7,'%d,%d,%d,%d'%(rule,(W-k)%W if 'string' in sys.argv else k,A,B))
