import json
from z3 import *
d=json.load(open('page02.json'))['evidence'][0]['json'];n=d['size']
s=Solver()
cell=[[Bool('c%d_%d'%(r,c)) for c in range(n)] for r in range(n)]
def line(cells,spec,tag):
    runs=spec['runs'];k=len(runs)
    st=[Int('%s_s%d'%(tag,i)) for i in range(k)];ln=[]
    for i,r in enumerate(runs):
        if r is None:
            l=Int('%s_l%d'%(tag,i));s.add(l>=1);ln.append(l)
        else: ln.append(IntVal(r))
    s.add(st[0]>=0)
    for i in range(k-1): s.add(st[i+1]>=st[i]+ln[i]+1)
    s.add(st[k-1]+ln[k-1]<=n)
    s.add(Sum(ln)==spec['total'])
    for x in range(n):
        s.add(cells[x]==Or([And(st[i]<=x,x<st[i]+ln[i]) for i in range(k)]))
for r in range(n): line(cell[r],d['rows'][r],'r%d'%r)
for c in range(n): line([cell[r][c] for r in range(n)],d['columns'][c],'k%d'%c)
cnt=lambda cs:Sum([If(x,1,0) for x in cs])
h=n//2
for q,(r0,c0) in zip(d['quadrants'],[(0,0),(0,h),(h,0),(h,h)]):
    s.add(cnt([cell[r][c] for r in range(r0,r0+h) for c in range(c0,c0+h)])==q)
s.add(cnt([cell[i][i] for i in range(n)])==d['diagonals'][0])
s.add(cnt([cell[i][n-1-i] for i in range(n)])==d['diagonals'][1])
print(s.check())
m=s.model()
g=''.join('1' if is_true(m.eval(cell[r][c],model_completion=True)) else '0' for r in range(n) for c in range(n))
s.add(Or([cell[r][c]!=(g[r*n+c]=='1') for r in range(n) for c in range(n)]))
print('unique' if s.check()==unsat else 'NOT UNIQUE')
for r in range(n): print(g[r*n:(r+1)*n].replace('0','.').replace('1','#'))
open('ans/2.txt','w').write(g)
