from z3 import *
def solve(d):
    n=d['size']; g=[[Int('g%d_%d'%(r,c)) for c in range(n)] for r in range(n)]; s=Solver()
    for r in range(n):
        for c in range(n): s.add(g[r][c]>=1,g[r][c]<=n)
        s.add(Distinct(g[r])); s.add(Distinct([g[i][r] for i in range(n)]))
    cell=lambda i:g[i//n][i%n]
    for cg in d['cages']: s.add(Sum([cell(i) for i in cg['cells']])==cg['sum'])
    for i,v in d['givens']: s.add(cell(i)==v)
    assert s.check()==sat; m=s.model(); sol=[[m.eval(g[r][c]).as_long() for c in range(n)] for r in range(n)]
    s.add(Or([g[r][c]!=sol[r][c] for r in range(n) for c in range(n)])); print('unique',s.check()==unsat)
    return ''.join(str(v) for row in sol for v in row)
