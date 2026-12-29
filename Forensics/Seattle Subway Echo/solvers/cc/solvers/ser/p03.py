import json
from z3 import *
d=json.load(open('page03.json'))['evidence'][0]['json'];n=d['size']
X=[Int('x%d'%i) for i in range(n*n)];s=Solver()
for x in X: s.add(x>=1,x<=n)
for r in range(n):
    s.add(Distinct(X[r*n:(r+1)*n])); s.add(Distinct([X[c*n+r] for c in range(n)]))
for cg in d['cages']: s.add(Sum([X[i] for i in cg['cells']])==cg['sum'])
for i,v in d['givens']: s.add(X[i]==v)
print(s.check());m=s.model();g=[m[x].as_long() for x in X]
s.add(Or([X[i]!=g[i] for i in range(n*n)]));print('unique' if s.check()==unsat else 'NOT UNIQUE')
ans=''.join(map(str,g));print(ans);open('ans/3.txt','w').write(ans)
