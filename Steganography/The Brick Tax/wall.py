import io,contextlib,json,sys
with contextlib.redirect_stdout(io.StringIO()): exec(open("jigsaw.py").read())
best=[{i for i,v in c.items() if v==min(c.values())} for st in cand for c in st]
O=[best[4*k:4*k+4] for k in range(100)]
loose=[[set(cand[k][s]) for s in range(4)] for k in range(100)]
def solve(opt,limit=3,maxn=3_000_000):
    grid=[None]*100; used=set(); sols=[]; n=[0]; deep=[0]
    fit={}
    for k in range(100):
        for flags in ((r,c) for r in range(3) for c in range(3)):
            pass
    def dfs(pos,south,east):
        n[0]+=1
        if n[0]>maxn: return True
        if pos>deep[0]: deep[0]=pos
        if pos==100: sols.append(grid[:]); return len(sols)>=limit
        r,c=divmod(pos,10)
        needN={0} if r==0 else south[c]; needW={0} if c==0 else east
        for k in range(100):
            if k in used: continue
            N,W,S,E=opt[k]
            a=N&needN; b=W&needW
            if not a or not b: continue
            if (0 not in S if r==9 else not S-{0}) or (0 not in E if c==9 else not E-{0}): continue
            ns=south[:]; ns[c]=S-{0}
            grid[pos]=k; used.add(k)
            if dfs(pos+1,ns,E-{0}): return True
            used.discard(k)
        return False
    dfs(0,[None]*10,None)
    return sols,n[0],deep[0]
sols,n,deep=solve(O)
print('solutions',len(sols),'nodes',n,'depth',deep)
if not sols:
    sols,n,deep=solve(loose); print('loose solutions',len(sols),'nodes',n,'depth',deep)
for g in sols:
    blob=b''.join(D[k][10:] for k in g); L=int.from_bytes(blob[:2],'big'); txt=blob[2:2+L]
    print(g[:12]); 
    try: json.loads(txt); print('JSON OK',L); open('receipt.json','wb').write(txt)
    except Exception as e: print('bad',e); print(txt[:400])
