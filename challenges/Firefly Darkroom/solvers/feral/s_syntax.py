import sys
sys.setrecursionlimit(10000)
def solve(d):
    T=d['terminals']; n=len(T); leaf=d['leaf_costs']; rules=d['rules']; root=d['root']
    NT=sorted(leaf); best={}
    for i,t in enumerate(T):
        for A in NT: best[(i,i+1,A)]=(leaf[A][t],'%s(%d)'%(A,t))
    for ln in range(2,n+1):
        for i in range(0,n-ln+1):
            j=i+ln
            for P,L,R,c in rules:
                for k in range(i+1,j):
                    l=best.get((i,k,L)); r=best.get((k,j,R))
                    if l is None or r is None: continue
                    cand=(c+l[0]+r[0],'%s(%s,%s)'%(P,l[1],r[1]))
                    cur=best.get((i,j,P))
                    if cur is None or cand<cur: best[(i,j,P)]=cand
    c,s=best[(0,n,root)]; return '%d|%s'%(c,s)
