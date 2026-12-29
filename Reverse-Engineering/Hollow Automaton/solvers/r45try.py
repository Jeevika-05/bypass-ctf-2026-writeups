"""test alternative readings of record 45 by trying to open record 46"""
import sys,json
sys.path[:0]=['.','solvers']
from lib import *
from stage0 import cts,unlock
import r45
C=cts()
a,b=open('answers/45.txt').read().split('\n')
xyz,ties,rng=a.split('|')
R=load(45,1,'beacon-ranges.json');c=load(45,1,'relative-control.json')
allr=sorted(s['id'] for s in R['stations'])
q=[int(v) for v in xyz.split(',')]
r45.datum()
cands={'as-is':a,'all-nontrue':'%s|%s|%s'%(xyz,ties,','.join(r45.NONTRUE))}
for na,d in cands.items():
    for order in ([d,b],[b,d]):
        try:m=unlock(C[45],46,'\n'.join(order));print('OPENS with',na,order[0]==d);save(45,order);break
        except Exception:pass
    else:print('no',na)
