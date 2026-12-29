from z3 import *
def solve(d):
    n=d['size']; s=Solver(); cell=[[Bool('c%d_%d'%(r,c)) for c in range(n)] for r in range(n)]
    def line(cells,clue,tag):
        runs=clue['runs']; k=len(runs); st=[Int('%s_s%d'%(tag,i)) for i in range(k)]; ln=[]
        for i,v in enumerate(runs):
            if v is None: l=Int('%s_l%d'%(tag,i)); s.add(l>=1); ln.append(l)
            else: ln.append(v)
        s.add(st[0]>=0) if k else None
        for i in range(k-1): s.add(st[i+1]>=st[i]+ln[i]+1)
        if k: s.add(st[-1]+ln[-1]<=n)
        s.add(Sum(ln)==Sum([0]+[If(1==1,0,0)])+sum(0 for _ in [0]) + clue['total'] if False else Sum(ln)==clue['total'])
        for j in range(n):
            s.add(cells[j]==Or([And(st[i]<=j,j<st[i]+ln[i]) for i in range(k)]) if k else cells[j]==False)
    for r in range(n): line(cell[r],d['rows'][r],'r%d'%r)
    for c in range(n): line([cell[r][c] for r in range(n)],d['columns'][c],'k%d'%c)
    cnt=lambda cs:Sum([If(x,1,0) for x in cs]); h=n//2
    quads=[(0,0),(0,h),(h,0),(h,h)]
    for (r0,c0),q in zip(quads,d['quadrants']): s.add(cnt([cell[r][c] for r in range(r0,r0+h) for c in range(c0,c0+h)])==q)
    s.add(cnt([cell[i][i] for i in range(n)])==d['diagonals'][0]); s.add(cnt([cell[i][n-1-i] for i in range(n)])==d['diagonals'][1])
    assert s.check()==sat
    m=s.model(); g=[[1 if is_true(m.eval(cell[r][c],model_completion=True)) else 0 for c in range(n)] for r in range(n)]
    s.add(Or([cell[r][c]!=bool(g[r][c]) for r in range(n) for c in range(n)]))
    print('unique:',s.check()==unsat)
    return ''.join(str(v) for row in g for v in row)
